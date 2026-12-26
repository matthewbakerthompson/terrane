"""The drawing as a draw.io file, the whiteboard most teams keep.

The reader (`drawio_import`) brings a draw.io file in; this is the way
back out: every picture of the estate, or of a sketch, as a page of one
`.drawio` file, each box where the engine's own layout put it, in the
shape and the colors the SVG has, each boundary a container holding what
sits in it, each line an orthogonal edge through the bends the router laid
down with its label on it, so a team opens the estate in diagrams.net,
moves what the meeting needs moved, and keeps the file beside the model.
The styles are the ones the reader takes back to their types (a cylinder
a data asset, an ellipse an actor, a hexagon a capability, a parallelogram
a technology service, a document a policy, a card a product, an octagon a
control, a process a process), so a page exported and read again is the
sketch it came from, domains included.

The file is written uncompressed, each page's `mxGraphModel` inline, with
no timestamp, so the same estate is the same bytes and the file diffs in
git. What the page does not carry: the mark in a box's corner (a mark is
the app's icon file), the legend and the title block (a page has a name),
and a map with nothing connected (a tile map is the app's HTML and has no
scene). The technology line under a name rides as the box's tooltip, so
the name reads back as the name.

What a diagram draws of its own on the canvas (frames, notes, text, shapes
and lines) is on its page too, stacked as the canvas stacks it and in its
fills, each frame a container of what sits in it. Each rides on an object
marked `aac_own`, which the reader leaves out: it is not a record.
"""

from __future__ import annotations

import base64
import math
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from . import uml
from .draw.annotations import BAND, CAPTION_INK, CAPTION_STEP, INK, TILE_GAP, Own, icon_place, tile_box
from .draw.shapes import HEADLESS
from .draw.uml import PAD as CLASS_PAD
from .icons import mark_file
from .draw.svg import EDGE, Scene, SceneBoundary, SceneEdge, SceneNode
from .markup import escape, quoteattr
from .schema import ENTITY_TYPES, RELATION_TYPES

MARGIN = 20
#: draw.io styles by the method's type, the ones the reader takes back to
#: the type; a type not here is drawn by its shape.
TYPE_STYLES: Dict[str, str] = {
    "data_assets": "shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=8;",
    # ArchiMate's business object, which draw.io draws as a box with a band
    # across its head, and which the reader takes back to the type.
    "business_objects": "shape=mxgraph.archimate3.businessObject;overflow=fill;",
    "actors": "ellipse;",
    "capabilities": "shape=hexagon;perimeter=hexagonPerimeter2;spacingLeft=14;spacingRight=14;",
    "processes": "shape=process;",
    "tech_services": "shape=parallelogram;perimeter=parallelogramPerimeter;",
    "policies": "shape=document;",
    "products": "shape=card;",
    "controls": "shape=mxgraph.basic.octagon2;",
}
SHAPE_STYLES: Dict[str, str] = {
    "round-rectangle": "rounded=1;",
    "pill": "rounded=1;arcSize=50;",
    "rectangle": "rounded=0;",
    "ellipse": "ellipse;",
    "barrel": "shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=8;",
    "hexagon": "shape=hexagon;perimeter=hexagonPerimeter2;spacingLeft=14;spacingRight=14;",
    "round-hexagon": "shape=hexagon;perimeter=hexagonPerimeter2;spacingLeft=14;spacingRight=14;rounded=1;",
    "rhomboid": "shape=parallelogram;perimeter=parallelogramPerimeter;",
    "tag": "shape=step;perimeter=stepPerimeter;",
    "round-tag": "shape=card;",
    "octagon": "shape=mxgraph.basic.octagon2;",
    "round-octagon": "shape=mxgraph.basic.octagon2;rounded=1;",
    "cut-rectangle": "shape=document;",
    "pentagon": "shape=process;",
    "diamond": "rhombus;",
    "round-diamond": "rhombus;rounded=1;",
}
COMMON = "whiteSpace=wrap;html=1;fontSize=12;fontStyle=1;"
BOUNDARY = ("rounded=1;whiteSpace=wrap;html=1;container=1;collapsible=0;verticalAlign=top;align=left;"
            "spacingLeft=8;spacingTop=2;fontSize=11;fontStyle=1;")
LABEL_INK = "#3f4a5c"


def _f(value: float) -> str:
    text = "%.1f" % value
    return text[:-2] if text.endswith(".0") else text


def _html(text: str) -> str:
    """Words as an HTML label holds them, a line break a `<br>`."""
    return escape(text).replace("\n", "<br>")


def _own_label(o: Own) -> str:
    """A shape's words as the canvas sets them: its first line the name,
    bold, and the rest a caption two sizes down; anything else's as they
    are."""
    lines = [p for p in o.label.split("\n") if p.strip()]
    if o.role == "shape" and o.shape == "class" and o.tiers:
        # Its kind over its name in the header, as the picture sets them; HTML,
        # so what is typed is escaped and shown as typed.
        name = escape(lines[0].strip()) if lines else ""
        if o.stereotype == uml.STEREOTYPES["abstract"]:
            name = "<i>%s</i>" % name
        kind = ('<span style="font-weight:normal;font-size:%spx;color:%s">%s</span><br>'
                % (_f(o.size - CAPTION_STEP), CAPTION_INK, escape(o.stereotype)) if o.stereotype else "")
        return kind + name
    if o.role == "shape" and o.shape == "entity" and not o.corners:
        # Its name alone, in its band; its columns are a cell of their own.
        return escape(lines[0]) if lines else ""
    if o.listed:
        # A list's lines, each after its bullet.
        return _html("\n".join("• " + p if p.strip() else p for p in o.label.split("\n")))
    if o.role != "shape" or len(lines) < 2:
        return _html(o.label)
    return "<b>%s</b>" % escape(lines[0]) + "".join(
        '<br><span style="font-size:%spx;color:%s">%s</span>' % (_f(o.size - 2), "#6e655a" if o.words == OWN_INK else o.words,
                                                                escape(p)) for p in lines[1:])


def own_rows_cell(o: Own, cell_id: str) -> List[str]:
    """An entity's columns as words in its box under its band, at the left,
    each on its own line: a cell of the entity's, so it moves with it."""
    if o.role != "shape" or o.shape != "entity" or o.corners:
        return []
    rows = [" ".join(p.split()) for p in o.label.split("\n")[1:] if p.strip()]
    if not rows:
        return []
    x1, y1, x2, y2 = o.box
    style = ("text;html=1;align=left;verticalAlign=top;spacingLeft=8;spacingTop=4;whiteSpace=nowrap;overflow=hidden;"
             "connectable=0;movable=0;resizable=0;deletable=0;fontSize=%s;fontColor=%s;" % (_f(o.size - 2), o.words))
    return ['    <mxCell id=%s value=%s style=%s vertex="1" parent=%s>' % (
                quoteattr(cell_id + "-rows"), quoteattr("<br>".join(escape(r) for r in rows)), quoteattr(style),
                quoteattr(cell_id)),
            '      <mxGeometry x="0" y="30" width="%s" height="%s" as="geometry"/>' % (_f(x2 - x1), _f(max(1.0, y2 - y1 - 30))),
            "    </mxCell>"]


def _exact(value: float) -> str:
    """A length to the hundredth, for the cells of a stack that add up to
    a class's height; `_f`'s tenth drifts by a few hundredths in a column."""
    return ("%.2f" % value).rstrip("0").rstrip(".")


#: The height of the rule between a class's compartments, draw.io's own for
#: its `line` cell; half of it is taken from the room each side holds.
DIVIDER = 8.0
CLASS_STYLE = ("swimlane;fontStyle=1;align=center;verticalAlign=top;childLayout=stackLayout;horizontal=1;"
               "startSize=%s;horizontalStack=0;resizeParent=1;resizeParentMax=0;resizeLast=0;collapsible=0;"
               "marginBottom=0;")


def own_class_cells(o: Own, cell_id: str) -> List[str]:
    """A class's members as draw.io's own class shape has them: a text cell
    for each, one under the other from under the band, and a `line` cell
    between compartments, so each can be edited where it is and the stack
    lays itself out again. The cells add up to `terrane.uml`'s heights: the
    room a compartment has over and under its rows is held by the first
    row's and the last row's own, less the half of the rule beside it."""
    if o.role != "shape" or o.shape != "class" or not o.tiers:
        return []
    width = o.box[2] - o.box[0]
    size = o.size - CAPTION_STEP
    row = size * uml.ROW_LEADING
    last = len(o.compartments) - 1
    down = o.tiers[0]
    out: List[str] = []

    def cell(name: str, value: str, style: str, height: float) -> None:
        nonlocal down
        out.extend(['    <mxCell id=%s value=%s style=%s vertex="1" parent=%s>' % (
                        quoteattr("%s-%s" % (cell_id, name)), quoteattr(value), quoteattr(style), quoteattr(cell_id)),
                    '      <mxGeometry x="0" y="%s" width="%s" height="%s" as="geometry"/>' % (_exact(down), _f(width), _exact(height)),
                    "    </mxCell>"])
        down += height

    for i, (rows, marks) in enumerate(zip(o.compartments, o.row_marks)):
        above = uml.COMPARTMENT_PAD - (DIVIDER / 2 if i else 0.0)
        below = uml.COMPARTMENT_PAD - (DIVIDER / 2 if i < last else 0.0)
        if not rows:
            cell("c%d" % i, "", "text;html=1;strokeColor=none;fillColor=none;connectable=0;", o.tiers[1 + i] - (
                DIVIDER / 2 if i else 0.0) - (DIVIDER / 2 if i < last else 0.0))
        for j, (text, mark) in enumerate(zip(rows, marks)):
            bits = (2 if "abstract" in mark else 0) | (4 if "static" in mark else 0)
            style = ("text;html=1;strokeColor=none;fillColor=none;align=left;verticalAlign=top;spacingLeft=%s;"
                     "spacingTop=%s;whiteSpace=nowrap;overflow=hidden;rotatable=0;connectable=0;fontSize=%s;fontColor=%s;%s"
                     % (_f(CLASS_PAD), _f(above if j == 0 else 0.0), _f(size), o.words, "fontStyle=%d;" % bits if bits else ""))
            cell("c%dr%d" % (i, j), escape(text), style,
                 row + (above if j == 0 else 0.0) + (below if j == len(rows) - 1 else 0.0))
        if i < last:
            cell("l%d" % (i + 1), "", "line;strokeWidth=%s;fillColor=none;align=left;verticalAlign=middle;spacingTop=-1;"
                 "spacingLeft=3;spacingRight=3;rotatable=0;labelPosition=right;points=[];portConstraint=eastwest;"
                 "strokeColor=%s;connectable=0;" % (_f(o.weight), o.edge), DIVIDER)
    return out


def own_icon_cell(o: Own, cell_id: str, corner: Tuple[float, float]) -> List[str]:
    """A shape's plain icon as an image in the shape's cell, so it moves
    with it: the icon's own markup, drawn in the ink the canvas draws it
    in. Nothing joins to it and it is not picked apart from its shape."""
    placed = icon_place(o)
    if placed is None:
        return []
    markup, x, y, side, ink, _down = placed
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="%s" stroke-width="2" '
           'stroke-linecap="round" stroke-linejoin="round">%s</svg>' % (ink, markup))
    # draw.io reads a data address without its `;base64`, the semicolon
    # being what parts one style from the next.
    style = ("shape=image;aspect=fixed;imageAspect=0;connectable=0;movable=0;resizable=0;editable=0;deletable=0;"
             "image=data:image/svg+xml,%s;" % base64.b64encode(svg.encode("utf-8")).decode("ascii"))
    return ['    <mxCell id=%s style=%s vertex="1" parent=%s>' % (quoteattr(cell_id + "-icon"), quoteattr(style), quoteattr(cell_id)),
            '      <mxGeometry x="%s" y="%s" width="%s" height="%s" as="geometry"/>' % (
                _f(x - corner[0]), _f(y - corner[1]), _f(side), _f(side)),
            "    </mxCell>"]


def _color(value: str, fallback: str) -> str:
    text = str(value or "").strip()
    return text if text.startswith("#") and len(text) in (4, 7) else fallback


def _dash(style: str) -> str:
    if style == "dashed":
        return "dashed=1;"
    if style == "dotted":
        return "dashed=1;dashPattern=1 2;"
    return ""


def node_style(node: SceneNode) -> str:
    """The box's style: its shape by type where the reader knows the type,
    else by the painter's shape, in its own fill, stroke and ink."""
    shape = TYPE_STYLES.get(node.type) or SHAPE_STYLES.get(node.shape) or "rounded=1;"
    return "".join([shape, COMMON, "fillColor=%s;strokeColor=%s;fontColor=%s;strokeWidth=%s;" % (
        _color(node.fill, "#ffffff"), _color(node.stroke, "#8f9bb5"), _color(node.ink, "#0f172a"), _f(node.width)),
        _dash(node.dash), "opacity=55;" if node.faded else ""])


def boundary_style(b: SceneBoundary) -> str:
    return "".join([BOUNDARY, "fillColor=%s;strokeColor=%s;fontColor=%s;strokeWidth=%s;" % (
        _color(b.fill, "#f3f5fb"), _color(b.stroke, "#8f9bb5"), _color(b.ink, "#3b4a6b"), _f(b.width)), _dash(b.dash)])


def edge_style(e: SceneEdge, layered: bool) -> str:
    """A routed line follows its bends as an orthogonal edge; a lone line
    runs straight; a curve is draw.io's curve through its control point."""
    if e.curved:
        route = "curved=1;"
    elif len(e.points) > 2:
        route = "edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;"
    else:
        route = ""
    head = "endArrow=none;" if e.kind in HEADLESS else "endArrow=blockThin;endFill=1;"
    return "".join([route, "html=1;strokeColor=%s;strokeWidth=%s;%s" % (
        EDGE, "1.6" if layered else "1.3", head), _dash(e.style), "" if layered else "opacity=45;",
        "fontColor=%s;fontSize=10;labelBackgroundColor=#ffffff;" % LABEL_INK])


#: The diagram's own shapes as draw.io's nearest: the outlines are draw.io's,
#: the fills, edges and words the canvas's.
OWN_SHAPES: Dict[str, str] = {
    "rectangle": "rounded=0;",
    "rounded": "rounded=1;absoluteArcSize=1;arcSize=12;",
    "ellipse": "ellipse;",
    "diamond": "rhombus;",
    "hexagon": "shape=hexagon;perimeter=hexagonPerimeter2;size=0.25;",
    "cylinder": "shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=8;",
    "cloud": "ellipse;shape=cloud;",
    "document": "shape=document;boundedLbl=1;",
    "person": "shape=actor;",
    "callout": "shape=callout;perimeter=calloutPerimeter;",
    # An entity is draw.io's box with a band across its top for its name
    # (its swimlane), and its columns a cell of words in it, at the left
    # (own_rows_cell). As one box of words, draw.io set name and columns
    # alike in its middle, with no band.
    "entity": "swimlane;startSize=30;horizontal=1;collapsible=0;swimlaneLine=1;",
    "lifeline": "shape=umlLifeline;perimeter=lifelinePerimeter;size=40;",
    # draw.io's own BPMN shapes, each with its words under it.
    "start-event": "shape=mxgraph.bpmn.shape;perimeter=ellipsePerimeter;outline=standard;symbol=general;"
                   "verticalLabelPosition=bottom;verticalAlign=top;",
    "end-event": "shape=mxgraph.bpmn.shape;perimeter=ellipsePerimeter;outline=end;symbol=general;"
                 "verticalLabelPosition=bottom;verticalAlign=top;",
    "gateway": "shape=mxgraph.bpmn.shape;perimeter=rhombusPerimeter;background=gateway;outline=none;"
               "symbol=exclusiveGw;verticalLabelPosition=bottom;verticalAlign=top;",
    "parallel-gateway": "shape=mxgraph.bpmn.shape;perimeter=rhombusPerimeter;background=gateway;outline=none;"
                        "symbol=parallelGw;verticalLabelPosition=bottom;verticalAlign=top;",
    "parallelogram": "shape=parallelogram;perimeter=parallelogramPerimeter;fixedSize=1;",
    "trapezoid": "shape=trapezoid;perimeter=trapezoidPerimeter;fixedSize=1;",
    "triangle": "triangle;direction=north;",
    "star": "shape=mxgraph.basic.star;",
    "activation": "rounded=0;",
}
OWN_INK = "#2e2a25"


def own_style(o: Own) -> str:
    """A shape, note, text or frame of the diagram's own as the canvas draws
    it: a frame a rounded container with its name in its corner, a note a
    box with its words at the top, text words alone, a shape its outline
    with its words in the middle."""
    paint = "fillColor=%s;strokeColor=%s;strokeWidth=%s;fontSize=%s;fontColor=%s;%s%s" % (
        o.fill, o.edge, _f(o.weight), _f(o.size), o.words, "shadow=1;" if o.shadow else "",
        "fillOpacity=%d;" % round(o.opacity * 100) if o.opacity < 1 else "")
    # Its corners, where it has any to round: later in the style than its
    # kind's, so they win.
    corners = ("rounded=1;absoluteArcSize=1;arcSize=%s;" % _f(2 * o.corners) if o.corners
               else "rounded=0;" if o.corners == 0 else "")
    # How its words are set, as draw.io's fontStyle bits (bold 1, italic 2,
    # underline 4, struck 8; a frame's name is bold already) and its align,
    # later in the style than its kind's, so they win.
    bits = ((1 if o.bold or o.role == "frame" else 0) | (2 if o.italic else 0) | (4 if o.underline else 0)
            | (8 if o.strike else 0))
    words = (("fontStyle=%d;" % bits if bits and (bits != 1 or o.role != "frame") else "")
             + ("align=%s;" % o.align if o.align and not o.listed and o.role != "frame" else ""))
    if o.role == "frame":
        look = ("rounded=1;absoluteArcSize=1;arcSize=12;container=1;collapsible=0;align=left;verticalAlign=top;"
                "spacing=0;spacingLeft=12;spacingTop=8;spacingRight=12;fontStyle=1;")
    elif o.role == "note":
        look = "rounded=0;align=left;verticalAlign=top;spacing=10;"
    elif o.role == "text":
        look = "text;align=left;verticalAlign=top;spacing=2;"
    elif o.role == "shape" and o.shape == "class" and o.tiers:
        # draw.io's own class shape: the band is its header, the members
        # cells in it (own_class_cells).
        look = CLASS_STYLE % _f(o.tiers[0])
    else:
        look = OWN_SHAPES.get(o.shape, "rounded=0;") + "align=center;verticalAlign=middle;spacing=8;"
        # Its plain icon is a cell of its own over its name (own_icon_cell):
        # the name moves down by the room the icon takes.
        placed = icon_place(o)
        if placed is not None and placed[5]:
            look += "spacingTop=%s;" % _f(placed[5])
    turn = "rotation=%s;" % _f(o.rotate % 360) if o.rotate else ""
    mark = mark_file(o.icon) if o.look == "tiles" and o.role == "shape" and o.icon else None
    if mark is not None:
        # A provider's or vendor's own mark stands in the tile's place, as
        # the picture draws it: the cell is the mark, its words under it. It
        # went as a tile of plain color, and a cloud diagram opened in
        # draw.io had lost every logo.
        return ("shape=image;aspect=fixed;imageAspect=0;image=data:image/svg+xml,%s;verticalLabelPosition=bottom;"
                "verticalAlign=top;labelPosition=center;align=center;spacingTop=%s;whiteSpace=wrap;html=1;fontSize=%s;"
                "fontColor=%s;%s%s"
                % (base64.b64encode(mark.read_bytes()).decode("ascii"), _f(TILE_GAP), _f(o.size), o.words,
                   words.replace("align=%s;" % o.align, ""), turn))
    if o.look == "tiles" and o.role == "shape" and o.tint:
        # As tiles: the tile itself, light at the top and deep at the foot,
        # its words under it; the cell is the tile, as the canvas's line
        # ends on it.
        return ("rounded=1;absoluteArcSize=1;arcSize=%s;fillColor=%s;gradientColor=%s;gradientDirection=south;"
                "strokeColor=none;verticalLabelPosition=bottom;verticalAlign=top;labelPosition=center;align=center;"
                "spacingTop=%s;whiteSpace=wrap;html=1;fontSize=%s;fontColor=%s;%s%s%s"
                % (_f(2 * (o.corners if o.corners is not None else 12)), o.tint[0], o.tint[1], _f(TILE_GAP),
                   _f(o.size), o.words, "fillOpacity=%d;" % round(o.opacity * 100) if o.opacity < 1 else "",
                   words.replace("align=%s;" % o.align, ""), turn))
    # An entity's band in the band's color, its box under it in its own.
    banded = ("fillColor=%s;swimlaneFillColor=%s;fontStyle=1;" % (BAND, o.fill)
              if o.role == "shape" and o.shape == "entity" and not o.corners else
              # A class's name is ink on the band whatever its fill.
              "fillColor=%s;swimlaneFillColor=%s;fontStyle=1;fontColor=%s;" % (BAND, o.fill, INK)
              if o.role == "shape" and o.shape == "class" and o.tiers else "")
    return (look + "whiteSpace=wrap;html=1;" + paint + (("dashed=1;dashPattern=%s;" % ("2 3" if o.dotted else "6 4"))
                                                        if o.dashed else "") + corners
            + words + banded + turn)


#: Each head (V16) as draw.io's own marker draws it nearest, and whether
#: the marker is filled.
DRAWIO_HEADS = {"arrow": ("block", 1), "open-arrow": ("open", 0), "dot": ("oval", 1), "inherits": ("block", 0),
                "made-of": ("diamond", 1), "has": ("diamond", 0), "depends-on": ("open", 0),
                "one": ("ERmandOne", 0), "many": ("ERmany", 0), "one-or-many": ("ERoneToMany", 0),
                "none-or-one": ("ERzeroToOne", 0), "none-or-many": ("ERzeroToMany", 0), "serving": ("open", 0),
                "triggering": ("block", 1), "flow": ("block", 1), "realization": ("block", 0),
                "assignment": ("block", 1), "access": ("openThin", 0)}


def own_line_style(o: Own) -> str:
    """A line of the diagram's own: straight, square through its turns, or
    curved through them, with its heads."""
    route = {"square": "edgeStyle=orthogonalEdgeStyle;rounded=%d;" % (1 if o.turns == "rounded" else 0),
             "curved": "curved=1;"}.get(o.route, "rounded=1;" if o.turns == "rounded" else "")
    start, end = (("%sArrow=%s;%sFill=%d;" % (k, DRAWIO_HEADS[h][0], k, DRAWIO_HEADS[h][1]))
                  if h in DRAWIO_HEADS else "%sArrow=none;" % k for k, h in zip(("start", "end"), o.heads))
    # An end held at a point of its box, as draw.io holds a joined end: a
    # share to the thousandth, as the file has it: _f's tenth would have
    # made 0.25 into 0.2.
    held = "".join("%sX=%s;%sY=%s;%sPerimeter=0;" % (k, format(round(v[0], 3), "g"), k, format(round(v[1], 3), "g"), k)
                   for k, v in (("exit", o.from_at), ("entry", o.to_at)) if v)
    return "".join([route, held, "html=1;strokeColor=%s;strokeWidth=%s;" % (o.edge, _f(o.weight)), end, start,
                    ("dashed=1;dashPattern=%s;" % ("2 3" if o.dotted else "6 4")) if o.dashed else "",
                    "fontSize=%s;fontColor=%s;labelBackgroundColor=#fffdf8;labelBorderColor=#2e2a25;" % (
                        _f(o.size), OWN_INK)])


def _own_order(items: Sequence[Own]) -> List[Own]:
    """A layer's own in the list's order, each frame before what sits in
    it: draw.io reads a cell's parent from the cells before it."""
    left, out, done = list(items), [], set()
    while left:
        ready = [o for o in left if not o.within or o.within in done or all(p.key != o.within for p in left)]
        if not ready:
            ready = left[:1]
        for o in ready:
            out.append(o)
            done.add(o.key)
        left = [o for o in left if o.key not in done]
    return out


def _along(points: Sequence[Tuple[float, float]], at: Tuple[float, float]) -> Tuple[float, Tuple[float, float]]:
    """The share of the line's length at the point of it nearest `at`,
    and that point."""
    lengths = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(points, points[1:])]
    total = sum(lengths) or 1.0
    best = (float("inf"), 0.0, points[0])
    walked = 0.0
    for (a, b), length in zip(zip(points, points[1:]), lengths):
        if length:
            u = ((at[0] - a[0]) * (b[0] - a[0]) + (at[1] - a[1]) * (b[1] - a[1])) / (length * length)
            u = min(1.0, max(0.0, u))
        else:
            u = 0.0
        p = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        d = math.hypot(at[0] - p[0], at[1] - p[1])
        if d < best[0]:
            best = (d, (walked + u * length) / total, p)
        walked += length
    return best[1], best[2]


def kinds_by_interface(records, root: Optional[Path] = None) -> Dict[str, str]:
    """Each interface's connection kind by its id, read off its style and
    protocol against the kinds at `root` (the estate's own after the
    shipped ones; the shipped ones alone when no root is given); an
    interface of no kind is left out."""
    from .connections import kind_of, load_connections
    from .library import LibraryError
    from .shipped import shipped_root

    try:
        catalog = load_connections(root if root is not None else shipped_root())
    except LibraryError:
        return {}
    out: Dict[str, str] = {}
    for record in records:
        if isinstance(record, dict) and record.get("interface_id"):
            found = kind_of(record, catalog)
            if found:
                out[str(record["interface_id"])] = found
    return out


def marks_for(records_by_type: Dict[str, Sequence[dict]], kinds: Optional[Dict[str, str]] = None,
              rows: Optional[Dict[str, Sequence[dict]]] = None) -> Dict[str, Dict[str, str]]:
    """What each box and line carries as the attributes of the object
    wrapping it, by record id: a thing's type, id and the fields the picture
    cannot say (its domain, since a band or a provider grouping is not a
    domain; its hosting; an actor's kind), and a connection's id, kind,
    name, protocol and what its kind proposes, as the record has them. The
    reader takes these over the labels, shapes and containers it reads a
    hand-drawn page by: the estate's own export read back would have added
    168 systems, their ids made from the labels."""
    from .render_plantuml import MARK_FIELDS, REL_MARK_FIELDS

    marks: Dict[str, Dict[str, str]] = {}
    for type_name, records in records_by_type.items():
        if type_name not in ENTITY_TYPES:
            continue
        pk = ENTITY_TYPES[type_name].pk
        for record in records:
            if not isinstance(record, dict):
                continue
            entity_id = str(record.get(pk) or "")
            if not entity_id:
                continue
            if type_name == "interfaces":
                mark = {"interface_id": entity_id}
                if (kinds or {}).get(entity_id):
                    mark["kind"] = kinds[entity_id]
                keys: Sequence[str] = ("name", "protocol") + tuple(REL_MARK_FIELDS)
            else:
                mark = {"type": type_name, "id": entity_id}
                keys = MARK_FIELDS
            for key in keys:
                value = record.get(key)
                if value not in (None, "", []):
                    mark[key] = ";".join(str(v) for v in value) if isinstance(value, list) else str(value)
            marks[entity_id] = mark
    # The rows, by relation and both ends, so a line that draws one carries
    # the row and its qualifier, and a line that draws none is derived: the
    # framework landscapes draw a parent capability to the framework its
    # children reference, and read back that was a new row; a line with no
    # label read as ReadWrite over a Read row.
    for relation, relation_rows in (rows or {}).items():
        spec = RELATION_TYPES.get(relation)
        if spec is None:
            continue
        for row in relation_rows:
            if not isinstance(row, dict):
                continue
            left, right = str(row.get(spec.left_column) or ""), str(row.get(spec.right_column) or "")
            mark = {"relation": relation}
            if spec.qualifier and row.get(spec.qualifier) not in (None, "", []):
                value = row[spec.qualifier]
                mark[spec.qualifier] = ";".join(str(v) for v in value) if isinstance(value, list) else str(value)
            marks.setdefault("%s::%s::%s" % (relation, left, right), mark)
    return marks


def _line_mark(e: SceneEdge, marks: Optional[Dict[str, Dict[str, str]]]) -> Optional[Dict[str, str]]:
    """What a line carries: its interface's mark, the row it draws, or
    that it was derived, when the page is written with marks at all."""
    if marks is None:
        return None
    if e.ref:
        return marks.get(e.ref)
    if e.kind == "sot":
        return {"field": "source_of_truth"}  # the line a view draws for a data asset's source of truth
    if e.kind == "offers":
        return {"field": "system_id"}  # an offered interface joined to the system offering it
    if e.kind in RELATION_TYPES:
        return (marks.get("%s::%s::%s" % (e.kind, e.source, e.target))
                or marks.get("%s::%s::%s" % (e.kind, e.target, e.source)) or {"derived": "1"})
    return None


def _attributes(mark: Optional[Dict[str, str]]) -> str:
    return "".join(" aac_%s=%s" % (key, quoteattr(value)) for key, value in (mark or {}).items())


def diagram_xml(scene: Scene, kinds: Optional[Dict[str, str]] = None,
                marks: Optional[Dict[str, Dict[str, str]]] = None) -> str:
    """One page's `mxGraphModel`: the drawing moved so its corner sits a
    margin in from the page's, boundaries first and nested, every box in
    its boundary's own coordinates as draw.io keeps a container's
    children, then the lines through their bends."""
    dx1, dy1, dx2, dy2 = scene.extent
    ox, oy = MARGIN - dx1, MARGIN - dy1
    width, height = int(math.ceil(dx2 - dx1 + 2 * MARGIN)), int(math.ceil(dy2 - dy1 + 2 * MARGIN))
    boundaries = {b.id: b for b in scene.boundaries}

    def origin(parent: Optional[str]) -> Tuple[float, float]:
        """Where a cell's coordinates start on the page: its boundary's
        corner, or the page's own, which is nought. The first cut took the
        drawing's offset for the page's corner and moved every top-level
        box by the margin twice."""
        b = boundaries.get(parent or "")
        if b is None:
            return 0.0, 0.0
        return ox + b.box[0], oy + b.box[1]

    def parent_of(parent: Optional[str]) -> str:
        return parent if parent in boundaries else "1"

    out: List[str] = ['<mxGraphModel dx="0" dy="0" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" '
                      'arrows="1" fold="1" page="1" pageScale="1" pageWidth="%d" pageHeight="%d" math="0" shadow="0">'
                      % (width, height), "  <root>", '    <mxCell id="0"/>', '    <mxCell id="1" parent="0"/>']
    ids = {n.id for n in scene.nodes}
    # The diagram's own, stacked as the canvas stacks them: a frame on the
    # bare sheet first, under the estate; one inside a boundary as that
    # boundary's first child, over its fill and under what is in it; the
    # rest last, over everything. Each rides on an object marked `aac_own`,
    # so the reader leaves it out: a note read back is not a system.
    own_cell_id = {o.key: "own-" + o.key for o in scene.own}
    own_box = {o.key: o.box for o in scene.own if o.role != "line"}

    def own_cells(layer: object, parent: str) -> None:
        for o in _own_order([o for o in scene.own if o.role != "line" and o.layer == layer]):
            if o.within in own_box:
                parent_id, (px, py) = own_cell_id[o.within], (ox + own_box[o.within][0], oy + own_box[o.within][1])
            else:
                parent_id, (px, py) = parent_of(parent), origin(parent)
            x1, y1, x2, y2 = tile_box(o.box) if o.look == "tiles" and o.role == "shape" else o.box
            # A link is draw.io's own, which it opens and marks itself.
            out.append('    <UserObject id=%s label=%s aac_own=%s%s>' % (
                quoteattr(own_cell_id[o.key]), quoteattr(_own_label(o)), quoteattr(o.role),
                " link=%s" % quoteattr(o.link) if o.link else ""))
            out.append('      <mxCell style=%s vertex="1" parent=%s>' % (quoteattr(own_style(o)), quoteattr(parent_id)))
            out.append('        <mxGeometry x="%s" y="%s" width="%s" height="%s" as="geometry"/>' % (
                _f(ox + x1 - px), _f(oy + y1 - py), _f(x2 - x1), _f(y2 - y1)))
            out.append("      </mxCell>")
            out.append("    </UserObject>")
            out.extend(own_rows_cell(o, own_cell_id[o.key]))
            out.extend(own_class_cells(o, own_cell_id[o.key]))
            out.extend(own_icon_cell(o, own_cell_id[o.key], (x1, y1)))

    def own_lines() -> None:
        for o in scene.own:
            if o.role != "line" or len(o.points) < 2:
                continue
            ends = []
            for name, key in (("source", o.source), ("target", o.target)):
                cell = own_cell_id.get(key) if key in own_box else key if key in ids else ""
                ends.append(" %s=%s" % (name, quoteattr(cell)) if cell else "")
            out.append('    <UserObject id=%s label=%s aac_own="line">' % (quoteattr(own_cell_id[o.key]),
                                                                           quoteattr(_html(o.label))))
            out.append('      <mxCell style=%s edge="1" parent="1"%s%s>' % (quoteattr(own_line_style(o)), ends[0], ends[1]))
            # Its label's place along it, from -1 at the start to 1 at the end.
            put = "" if o.label_at == 0.5 else ' x="%s"' % format(round(2 * o.label_at - 1, 3), "g")
            out.append('        <mxGeometry%s relative="1" as="geometry">' % put)
            # An end on a point of the sheet is that point; an end on a box
            # is where draw.io puts it, on the box's outline.
            for name, (x, y), joined in (("sourcePoint", o.points[0], ends[0]), ("targetPoint", o.points[-1], ends[1])):
                if not joined:
                    out.append('          <mxPoint x="%s" y="%s" as="%s"/>' % (_f(ox + x), _f(oy + y), name))
            if len(o.points) > 2:
                out.append('          <Array as="points">')
                for x, y in o.points[1:-1]:
                    out.append('            <mxPoint x="%s" y="%s"/>' % (_f(ox + x), _f(oy + y)))
                out.append("          </Array>")
            out.append("        </mxGeometry>")
            out.append("      </mxCell>")
            out.append("    </UserObject>")
            # Its words at its start and its end, as draw.io labels an edge
            # more than once: a label of its own riding on it, a share in
            # from each end as the canvas places them.
            for place, words in (() if o.end_words else o.labels):
                out.append('    <mxCell id=%s value=%s style=%s vertex="1" connectable="0" parent=%s>' % (
                    quoteattr("%s~%s" % (own_cell_id[o.key], place)), quoteattr(_html(words)),
                    quoteattr("edgeLabel;html=1;align=center;verticalAlign=middle;resizable=0;points=[];fontSize=%s;"
                              "fontColor=%s;labelBackgroundColor=#fffdf8;labelBorderColor=#2e2a25;" % (_f(o.size), OWN_INK)),
                    quoteattr(own_cell_id[o.key])))
                out.append('      <mxGeometry x="%s" relative="1" as="geometry"><mxPoint as="offset"/></mxGeometry>'
                           % ("-0.7" if place == "start" else "0.7"))
                out.append("    </mxCell>")
            # A relationship's role and multiplicity: plain words, no tag,
            # centered on the spot the picture sets them at, which is the
            # nearest point of the line and the rest as the offset.
            for place, words, (bx1, by1, bx2, by2) in o.end_words:
                cx, cy = (bx1 + bx2) / 2, (by1 + by2) / 2
                t, (px, py) = _along(o.points, (cx, cy))
                out.append('    <mxCell id=%s value=%s style=%s vertex="1" connectable="0" parent=%s>' % (
                    quoteattr("%s~%s" % (own_cell_id[o.key], place)), quoteattr(_html(words)),
                    quoteattr("edgeLabel;html=1;align=center;verticalAlign=middle;resizable=0;points=[];fontSize=%s;"
                              "fontColor=%s;labelBackgroundColor=none;" % (_f(o.size), CAPTION_INK)),
                    quoteattr(own_cell_id[o.key])))
                out.append('      <mxGeometry x="%s" y="0" relative="1" as="geometry"><mxPoint x="%s" y="%s" as="offset"/>'
                           '</mxGeometry>' % (("%.3f" % (2 * t - 1)).rstrip("0").rstrip("."), _f(cx - px), _f(cy - py)))
                out.append("    </mxCell>")

    # The styles say `html=1`, so draw.io reads each label as HTML: escaped
    # for that first, or a name with a tag in it was one, an image from
    # another site included.
    own_cells("under", "1")
    for index, b in enumerate(scene.boundaries):
        px, py = origin(b.parent)
        x1, y1, x2, y2 = b.box
        out.append('    <mxCell id=%s value=%s style=%s vertex="1" parent=%s>' % (
            quoteattr(b.id), quoteattr(escape(" ".join(b.lines))), quoteattr(boundary_style(b)), quoteattr(parent_of(b.parent))))
        out.append('      <mxGeometry x="%s" y="%s" width="%s" height="%s" as="geometry"/>' % (
            _f(ox + x1 - px), _f(oy + y1 - py), _f(x2 - x1), _f(y2 - y1)))
        out.append("    </mxCell>")
        own_cells(index, b.id)
    for n in scene.nodes:
        px, py = origin(n.parent)
        geometry = '      <mxGeometry x="%s" y="%s" width="%s" height="%s" as="geometry"/>' % (
            _f(ox + n.x - n.w / 2 - px), _f(oy + n.y - n.h / 2 - py), _f(n.w), _f(n.h))
        mark = (marks or {}).get(n.id)
        if n.tech or mark:
            # The technology line rides as the tooltip, so the name reads
            # back as the name and not as the name with the platform after
            # it; the record's type, id and fields ride as attributes, so
            # the box reads back as the record and not as what its label,
            # shape and container suggest.
            out.append('    <UserObject id=%s label=%s%s%s>' % (
                quoteattr(n.id), quoteattr(escape(n.label)), " tooltip=%s" % quoteattr(n.tech) if n.tech else "",
                _attributes(mark)))
            out.append('      <mxCell style=%s vertex="1" parent=%s>' % (quoteattr(node_style(n)),
                                                                          quoteattr(parent_of(n.parent))))
            out.append("  " + geometry)
            out.append("      </mxCell>")
            out.append("    </UserObject>")
        else:
            out.append('    <mxCell id=%s value=%s style=%s vertex="1" parent=%s>' % (
                quoteattr(n.id), quoteattr(escape(n.label)), quoteattr(node_style(n)), quoteattr(parent_of(n.parent))))
            out.append(geometry)
            out.append("    </mxCell>")
    for e in scene.edges:
        if e.source not in ids or e.target not in ids:
            continue
        kind = (kinds or {}).get(e.ref, "") if e.ref else ""
        mark = _line_mark(e, marks)
        if kind or mark:
            # The connection's kind rides as an attribute of the object
            # wrapping the line, as a box's technology rides as its tooltip,
            # so the reader takes the line back as a connection of that
            # kind; its id and its record's own values ride the same way.
            out.append('    <UserObject id=%s label=%s%s%s>' % (
                quoteattr(e.id), quoteattr(escape(e.label)), " kind=%s" % quoteattr(kind) if kind else "", _attributes(mark)))
            out.append('      <mxCell style=%s edge="1" parent="1" source=%s target=%s>' % (
                quoteattr(edge_style(e, scene.layered)), quoteattr(e.source), quoteattr(e.target)))
        else:
            out.append('    <mxCell id=%s value=%s style=%s edge="1" parent="1" source=%s target=%s>' % (
                quoteattr(e.id), quoteattr(escape(e.label)), quoteattr(edge_style(e, scene.layered)), quoteattr(e.source),
                quoteattr(e.target)))
        bends = e.points[1:-1]
        # draw.io sets a label at the middle of its line; the engine put it
        # where it would not sit on a box, so the label goes there: the
        # position along the line nearest the spot, and the rest as offset.
        label_geometry = ' x="0"'
        offset = ""
        if e.label and e.label_at is not None and len(e.points) >= 2:
            t, (px, py) = _along(e.points, e.label_at)
            label_geometry = ' x="%s" y="0"' % ("%.3f" % (2 * t - 1)).rstrip("0").rstrip(".")
            offset = '        <mxPoint x="%s" y="%s" as="offset"/>' % (_f(e.label_at[0] - px), _f(e.label_at[1] - py))
        if bends or offset:
            out.append('      <mxGeometry%s relative="1" as="geometry">' % (label_geometry if offset else ""))
            if bends:
                out.append('        <Array as="points">')
                for x, y in bends:
                    out.append('          <mxPoint x="%s" y="%s"/>' % (_f(ox + x), _f(oy + y)))
                out.append("        </Array>")
            if offset:
                out.append(offset)
            out.append("      </mxGeometry>")
        else:
            out.append('      <mxGeometry relative="1" as="geometry"/>')
        out.append("    </mxCell>")
        if kind or mark:
            out.append("    </UserObject>")
    own_cells("over", "1")
    own_lines()
    out.append("  </root>")
    out.append("</mxGraphModel>")
    return "\n".join(out)


def render_drawio(pages: Sequence[Tuple[str, str, Scene]], kinds: Optional[Dict[str, str]] = None,
                  marks: Optional[Dict[str, Dict[str, str]]] = None) -> str:
    """The file: a `diagram` per (page id, name, scene), uncompressed;
    `kinds` is each interface's connection kind by id, which a line of
    one carries."""
    out = ['<mxfile host="architecture-as-code" version="24.0.0" type="device">']
    for page_id, name, scene in pages:
        out.append('  <diagram id=%s name=%s>' % (quoteattr(page_id), quoteattr(name)))
        out.extend("    " + line for line in diagram_xml(scene, kinds, marks).splitlines())
        out.append("  </diagram>")
    out.append("</mxfile>")
    return "\n".join(out) + "\n"


def _said(d: dict) -> str:
    """A band's or card's name, and the line the sheet draws under it
    (`cover`): a grid cell's advice, why a listed band is empty. The page
    drew the name alone, so the grid lost its advice here (the second
    review, 2026-11-30)."""
    name, cover = str(d.get("label") or ""), str(d.get("cover") or "")
    return "%s · %s" % (name, cover) if cover else name


def tile_scene(payload: dict, lay) -> Scene:
    """A map with nothing connected as a scene: the bands and cards the
    tile layout stacks as boundaries, the tiles as boxes where it put
    them, no lines. The painter has no scene for one, since the app draws
    it as HTML; the page draws the same boxes."""
    boundaries: List[SceneBoundary] = []
    for band in lay.bands:
        d = band.data
        boundaries.append(SceneBoundary(band.id, (band.x, band.y, band.x + band.w, band.y + band.h),
                                        d.get("bfill") or "#f3f5fb", d.get("bstroke") or "#8f9bb5", 1.0, "solid",
                                        [_said(d)], d.get("bink") or "#3b4a6b", 1, d.get("parent")))
    for card in lay.all_cards():
        d = card.data
        boundaries.append(SceneBoundary(card.id, (card.x, card.y, card.x + card.w, card.y + card.h),
                                        d.get("bfill") or "#ffffff", d.get("bstroke") or "#cdd5e1", 1.0, "solid",
                                        [_said(d)], d.get("bink") or "#3b4a6b", 2, d.get("parent")))
    nodes: List[SceneNode] = []
    for tile in lay.all_tiles():
        d = tile.data
        nodes.append(SceneNode(tile.id, "round-rectangle", tile.x + tile.w / 2, tile.y + tile.h / 2, tile.w, tile.h,
                               d.get("fill") or "#ffffff", d.get("stroke") or "#8f9bb5", float(tile.border or 1),
                               "solid", str(d.get("label") or ""), d.get("ink") or "#0f172a",
                               " ".join(tile.tech.lines) if tile.tech else "", False,
                               str(d.get("entityType") or ""), d.get("parent")))
    x1, y1, x2, y2 = lay.content
    return Scene((x1, y1, x2, y2), boundaries, [], nodes, True, "tiles")


def gather_scenes(model, views, palette, icons, components, web=None) -> Tuple[List[Tuple[str, str, Scene]], List[str]]:
    """Every picture view of the estate as a scene, bound once per subject
    where the view takes one, laid out as the pictures are (ELK through
    the browser on the machine where the app would use ELK); what could
    not be drawn, and why, in the notes."""
    from .draw import Undrawable, drawing_mode, render_svg
    from .draw.elk import open_runner
    from .draw.metrics import default_metrics
    from .draw.mode import is_tile_map
    from .draw.tiles import layout_tiles
    from .payload import graph_payload
    from .query import ViewError, bind, render_targets, resolve

    pages: List[Tuple[str, str, Scene]] = []
    notes: List[str] = []
    elk = open_runner(web) if web is not None else None
    try:
        for view in views:
            if view.kind in ("report", "timeline"):
                continue
            bound_views = []
            if view.parameters:
                for parameter, value in render_targets(model, view):
                    try:
                        bound_views.append((bind(view, {parameter: value}, model),
                                            "%s--%s" % (view.view_id, str(value))))
                    except ViewError as exc:
                        notes.append("%s: %s" % (view.view_id, exc))
            else:
                bound_views.append((view, view.view_id))
            for bound, page_id in bound_views:
                collected: list = []
                try:
                    graph = resolve(model, bound)
                    payload = graph_payload(model, bound, palette, icons, components, graph=graph)
                    drawing_mode(payload)
                    render_svg(payload, icon_loader=icons.read if icons is not None else None, elk=elk,
                               scene_out=collected)
                except (ViewError, Undrawable) as exc:
                    notes.append("%s: %s; left out" % (page_id, exc))
                    continue
                if not collected and is_tile_map(payload):
                    # Without the lens: a page or a slide's shapes have no
                    # legend to say what a faded tile or a gray line means.
                    collected.append(tile_scene(payload, layout_tiles(payload, 1240, default_metrics(), lens=False)))
                if not collected:
                    notes.append("%s: nothing to draw; left out" % page_id)
                    continue
                pages.append((page_id, bound.title, collected[0]))
    finally:
        if elk is not None:
            elk.close()
    return pages, notes


def export_drawio(model, views, out_path: Path, palette, icons, components, web=None) -> Tuple[Path, List[str]]:
    """Write every picture view of the estate as a page of one draw.io
    file at `out_path`; the path and the notes."""
    pages, notes = gather_scenes(model, views, palette, icons, components, web)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    kinds = kinds_by_interface(model.all_of("interfaces"), model.root)
    marks = marks_for({t: model.all_of(t) for t in ENTITY_TYPES}, kinds, {r: model.relation_rows(r) for r in RELATION_TYPES})
    out_path.write_text(render_drawio(pages, kinds, marks), encoding="utf-8", newline="\n")
    return out_path, notes
