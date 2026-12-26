"""Tests for a UML class diagram's file (terrane.uml, and the reader in
terrane.annotations): a class and a relationship are read as written, and
what UML does not have is refused saying what to fix. A relationship UML
has no such kind of -- an interface made an enumeration under its lines --
is read all the same, and misfit says why it is wrong.
"""

import math
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import jsonschema, uml  # noqa: E402
from terrane.annotations import AnnotationError, read  # noqa: E402
from terrane.query import parse_view  # noqa: E402
from terrane.draw import annotations as drawn  # noqa: E402
from terrane.draw.metrics import default_metrics  # noqa: E402
from terrane.uml import (CLASS_KEYS, KINDS, RELATION_KEYS, RELATIONS, VISIBILITY, as_line, class_height,  # noqa: E402
                         class_rows, member_text, misfit, self_loop)

ACCOUNT = {"key": "class-1", "role": "shape", "shape": "class", "label": "Account", "at": [0, 0], "size": [220, 90],
           "attributes": [{"name": "accountId", "type": "UUID", "visibility": "private"},
                          {"name": "openedOn", "type": "Date", "default": "today"}],
           "operations": [{"name": "close", "params": "reason: Text", "type": "void"}]}
OWNER = {"key": "class-2", "role": "shape", "shape": "class", "label": "Owner", "kind": "interface",
         "at": [400, 0], "size": [180, 60]}
LINE = {"key": "line-1", "role": "line", "from": "class-1", "to": "class-2", "relation": "composition",
        "roles": {"end": "owner"}, "multiplicity": {"start": "1", "end": "0..*"}}
#: The line with nothing a relationship of that kind could not have.
KEEP = {k: v for k, v in LINE.items() if k not in ("roles", "multiplicity")}
#: Each relationship's heads at its start and its end, and its dash.
WANT = {"association": ({"start": "none", "end": "none"}, None),
        "aggregation": ({"start": "has", "end": "none"}, None),
        "composition": ({"start": "made-of", "end": "none"}, None),
        "inheritance": ({"start": "none", "end": "inherits"}, None),
        "realization": ({"start": "none", "end": "inherits"}, "dashed"),
        "dependency": ({"start": "none", "end": "open-arrow"}, "dashed")}


class TestWords(unittest.TestCase):
    def test_the_words_are_the_ones_the_brief_names(self) -> None:
        self.assertEqual(KINDS, ("class", "interface", "abstract", "enum"))
        self.assertEqual(VISIBILITY, {"public": "+", "private": "-", "protected": "#", "package": "~"})
        self.assertEqual(RELATIONS, ("association", "aggregation", "composition", "inheritance", "realization",
                                     "dependency"))
        self.assertEqual(CLASS_KEYS, {"kind", "attributes", "operations", "values"})
        self.assertEqual(RELATION_KEYS, {"relation", "roles", "multiplicity", "navigable"})


class TestReading(unittest.TestCase):
    def refused(self, items: list) -> str:
        with self.assertRaises(AnnotationError) as caught:
            read(items, "here")
        return str(caught.exception)

    def test_read_as_written(self) -> None:
        got = read([ACCOUNT, OWNER, LINE], "here")
        self.assertEqual(got[0]["attributes"], ACCOUNT["attributes"])
        self.assertEqual(got[0]["operations"], ACCOUNT["operations"])
        self.assertEqual(got[2]["relation"], "composition")
        self.assertEqual(got[2]["multiplicity"], LINE["multiplicity"])

    def test_every_kind_and_every_relation_is_read(self) -> None:
        for kind in KINDS:
            with self.subTest(kind=kind):
                item = dict(OWNER, kind=kind)
                self.assertEqual(read([item], "here")[0]["kind"], kind)
        for relation in RELATIONS:
            with self.subTest(relation=relation):
                self.assertEqual(read([ACCOUNT, OWNER, dict(KEEP, relation=relation)], "here")[2]["relation"],
                                 relation)

    def test_an_enumeration_with_values_is_read(self) -> None:
        item = {k: v for k, v in dict(ACCOUNT, kind="enum", values=["OPEN", "CLOSED"]).items()
                if k not in ("attributes", "operations")}
        self.assertEqual(read([item], "here")[0]["values"], ["OPEN", "CLOSED"])

    def test_refused_saying_what_to_fix(self) -> None:
        for item, said in (
                (dict(ACCOUNT, kind="struct"), "kind is one of class, interface, abstract, enum"),
                (dict(ACCOUNT, attributes=[{"name": "a", "visibility": "secret"}]),
                 "visibility is one of public, private, protected, package"),
                (dict(ACCOUNT, attributes=[{"name": "a", "params": "x"}]), "an attribute has params"),
                (dict(ACCOUNT, attributes="a"), "attributes is a list"),
                (dict(ACCOUNT, attributes=[{"name": 1}]), "name is words"),
                (dict(ACCOUNT, kind="enum", values=["A"]),
                 "an enumeration has values, and neither attributes nor operations"),
                (dict(ACCOUNT, values=["A"]), "only an enumeration has values"),
                (dict(ACCOUNT, shape="rectangle"), "which a shape that is not a class does not"),
                (dict(ACCOUNT, rotate=15), "a class is not turned"),
                (dict(ACCOUNT, look={"icon": "box"}), "which a class does not take"),
                (dict(ACCOUNT, look={"fill": "mint", "opacity": 80, "weight": "l", "shadow": "none",
                                     "line": "dashed", "text": "l"}), None)):
            with self.subTest(said=said):
                if said is None:
                    read([item], "here")  # what a class's look has is read
                    continue
                self.assertIn(said, self.refused([item, OWNER]))

    def test_static_and_abstract_are_true_or_left_out(self) -> None:
        item = dict(ACCOUNT, attributes=[{"name": "count", "static": True}],
                    operations=[{"name": "open", "static": True, "abstract": True}])
        got = read([item], "here")[0]
        self.assertIs(got["attributes"][0]["static"], True)
        self.assertIs(got["operations"][0]["abstract"], True)
        for rows, said in (
                ({"attributes": [{"name": "a", "static": "yes"}]}, "static is true, or left out"),
                ({"attributes": [{"name": "a", "static": False}]}, "static is true, or left out"),
                ({"operations": [{"name": "a", "abstract": 1}]}, "abstract is true, or left out"),
                ({"attributes": [{"name": "a", "abstract": True}]}, "an attribute has abstract")):
            with self.subTest(said=said):
                self.assertIn(said, self.refused([dict(ACCOUNT, **rows)]))

    def test_a_relationship_is_refused_saying_what_to_fix(self) -> None:
        for line, said in (
                (dict(LINE, relation="friend"), "relation is one of association"),
                (dict(LINE, heads={"end": "dot"}), "says its heads by its relation"),
                (dict(LINE, ends="both"), "says its heads by its relation"),
                (dict(LINE, look={"line": "dashed"}), "says its dash by its relation"),
                (dict(LINE, labels={"start": "x"}), "roles and multiplicity"),
                (dict(LINE, navigable=True), "only an association is navigable"),
                (dict(LINE, relation="inheritance"),
                 "only an association, an aggregation or a composition has roles"),
                ({k: v for k, v in LINE.items() if k != "relation"}, "roles and multiplicity are a relation's")):
            with self.subTest(said=said):
                self.assertIn(said, self.refused([ACCOUNT, OWNER, line]))

    def test_an_association_is_navigable_or_not(self) -> None:
        got = read([ACCOUNT, OWNER, dict(LINE, relation="association", navigable=True)], "here")
        self.assertIs(got[2]["navigable"], True)
        self.assertIn("navigable is true or false",
                      self.refused([ACCOUNT, OWNER, dict(LINE, relation="association", navigable="yes")]))

    def test_a_relation_joins_classes(self) -> None:
        box = {"key": "class-2", "role": "shape", "label": "Box", "at": [400, 0], "size": [80, 40]}
        self.assertIn("line-1: a composition joins two classes, and class-2 is not one",
                      self.refused([ACCOUNT, box, LINE]))
        self.assertIn("an association joins two classes, and a point is not one",
                      self.refused([ACCOUNT, dict(LINE, relation="association", to=[10, 10])]))

    def test_a_relation_uml_does_not_have_is_read_and_named(self) -> None:
        # A kind changed under its lines must not make the file unreadable.
        read([ACCOUNT, OWNER, dict(KEEP, relation="inheritance")], "here")
        self.assertEqual(misfit("inheritance", "class", "interface"),
                         "a class realizes an interface; inheritance joins two classes or two interfaces")
        self.assertEqual(misfit("realization", "class", "class"), "a realization ends at an interface")
        self.assertEqual(misfit("inheritance", "enum", "class"), "an enumeration does not inherit")
        self.assertEqual(misfit("inheritance", "class", "abstract"), "")
        self.assertEqual(misfit("realization", "abstract", "interface"), "")
        self.assertEqual(misfit("dependency", "class", "enum"), "")
        # A class joined to itself: inheritance and realization never.
        self.assertEqual(misfit("inheritance", "class", "class", True), "a class does not inherit from itself")
        self.assertEqual(misfit("realization", "class", "class", True), "a realization ends at an interface")
        self.assertEqual(misfit("realization", "abstract", "interface", True), "a class does not realize itself")
        self.assertEqual(misfit("composition", "class", "class", True), "")

    def test_a_blank_name_is_read(self) -> None:
        # The panel marks it, and the file still saves.
        item = dict(ACCOUNT, attributes=[{"name": "", "type": "Text"}])
        self.assertEqual(read([item], "here")[0]["attributes"][0]["name"], "")

    def test_class_keys_are_a_classs_alone(self) -> None:
        note = {"key": "n", "role": "note", "at": [0, 0], "size": [100, 40], "kind": "class"}
        self.assertIn("which a note does not", self.refused([note]))
        # Nor does a note that says shape: class become one.
        self.assertIn("which a note does not", self.refused([dict(note, shape="class")]))

    def test_a_view_reads_and_the_schema_admits_them(self) -> None:
        data = {"view_id": "accounts", "title": "Accounts", "category": "Application", "kind": "diagram",
                "drawing": "uml", "annotations": [ACCOUNT, OWNER, LINE]}
        self.assertEqual(parse_view(data).drawing, "uml")
        try:
            import jsonschema as validator  # the third-party package, not terrane's
        except ImportError:
            self.skipTest("no JSON Schema validator installed")
        if not hasattr(validator, "Draft202012Validator"):
            self.skipTest("the installed validator predates draft 2020-12")
        check = validator.Draft202012Validator(jsonschema.view_schema())
        self.assertEqual([e.message for e in check.iter_errors(data)], [])
        bad = dict(data, annotations=[dict(ACCOUNT, kind="struct")])
        self.assertTrue(list(check.iter_errors(bad)))


class TestThePicture(unittest.TestCase):
    def svg(self, item: dict, look: str = "illustrated") -> str:
        item = read([item], "here")[0]
        return drawn.paint([item], (0.0, 0.0), {}, default_metrics(), "over", look=look)[0]

    def test_a_member_reads_as_uml_writes_it(self) -> None:
        self.assertEqual(member_text({"name": "accountId", "type": "UUID", "visibility": "private"}),
                         "- accountId: UUID")
        self.assertEqual(member_text({"name": "openedOn", "type": "Date", "default": "today"}),
                         "+ openedOn: Date = today")
        self.assertEqual(member_text({"name": "close", "params": "reason: Text", "type": "void"}, True),
                         "+ close(reason: Text): void")
        self.assertEqual(member_text({"name": "close"}, True), "+ close()")

    def test_its_height_is_its_rows(self) -> None:
        self.assertEqual(class_height(ACCOUNT), 98)              # 30 + (12 + 2 * 14.52) + (12 + 14.52), up
        self.assertEqual(class_height({"shape": "class"}), 50)   # 30 + 10 + 10
        self.assertEqual(class_height({"shape": "class", "kind": "enum", "values": ["A", "B"]}), 88)  # 46 + 12 + 29.04
        self.assertEqual(class_height(dict(ACCOUNT, look={"text": "l"})), 110)  # rows of 14 * 1.32 at size 16
        # What a hand wrote does not win over the rows; the width is the person's.
        self.assertEqual(read([ACCOUNT], "here")[0]["size"], [220, 98])

    def test_the_rows_are_in_compartments(self) -> None:
        stereotype, parts = class_rows(ACCOUNT)
        self.assertEqual(stereotype, "")
        self.assertEqual([[r["text"] for r in part] for part in parts],
                         [["- accountId: UUID", "+ openedOn: Date = today"], ["+ close(reason: Text): void"]])
        self.assertEqual(class_rows(OWNER)[0], "\u00abinterface\u00bb")
        self.assertEqual(class_rows(dict(OWNER, kind="abstract"))[0], "\u00ababstract\u00bb")
        enum = {"shape": "class", "kind": "enum", "values": ["A", "B"]}
        self.assertEqual(class_rows(enum), ("\u00abenumeration\u00bb", [[{"text": "A"}, {"text": "B"}]]))

    def test_it_is_drawn_in_its_compartments(self) -> None:
        svg = self.svg(ACCOUNT)
        self.assertIn("+ close(reason: Text): void", svg)
        self.assertIn("- accountId: UUID", svg)
        self.assertIn(drawn.BAND, svg)
        self.assertIn(">Account<", svg)

    def test_the_kind_is_said_over_the_name(self) -> None:
        self.assertIn("\u00abinterface\u00bb", self.svg(OWNER))
        abstract = self.svg(dict(OWNER, kind="abstract", label="Shape"))
        self.assertIn("\u00ababstract\u00bb", abstract)
        self.assertRegex(abstract, r'font-style="italic"[^>]*>Shape<')
        enum = self.svg({"key": "e", "role": "shape", "shape": "class", "kind": "enum", "label": "State",
                         "at": [0, 0], "size": [140, 40], "values": ["OPEN"]})
        self.assertIn("\u00abenumeration\u00bb", enum)
        self.assertIn(">OPEN<", enum)
        self.assertNotIn("\u00ab", self.svg(ACCOUNT))
        self.assertNotRegex(self.svg(ACCOUNT), r'font-style="italic"[^>]*>Account<')

    def test_static_is_underlined_and_abstract_italic(self) -> None:
        item = dict(ACCOUNT, attributes=[{"name": "count", "static": True}],
                    operations=[{"name": "open", "abstract": True}, {"name": "shut"}])
        svg = self.svg(item)
        self.assertRegex(svg, r'text-decoration="underline"[^>]*>\+ count<')
        self.assertRegex(svg, r'font-style="italic"[^>]*>\+ open\(\)<')
        self.assertNotRegex(svg, r'(underline|italic)"[^>]*>\+ shut\(\)<')

    def test_markup_in_a_name_is_shown_as_typed(self) -> None:
        item = dict(ACCOUNT, label="Box<b>", attributes=[{"name": "orders", "type": "List<Order>"}])
        svg = self.svg(item)
        self.assertIn("+ orders: List&lt;Order&gt;", svg)
        self.assertIn(">Box&lt;b&gt;<", svg)
        self.assertNotIn("<b>", svg)

    def test_a_long_row_is_cut_and_stays_inside(self) -> None:
        item = dict(ACCOUNT, size=[80, 90], attributes=[{"name": "averyveryverylongname", "type": "Text"}])
        svg = self.svg(item)
        self.assertIn("\u2026<", svg)
        self.assertNotIn("averyveryverylongname", svg)
        for x in re.findall(r'<text x="([\d.]+)"', svg):
            self.assertLess(float(x), 80)

    def test_icon_tiles_draw_the_same_rows_and_no_tile(self) -> None:
        tiles = self.svg(ACCOUNT, "tiles")
        self.assertEqual(tiles, self.svg(ACCOUNT))
        self.assertNotIn('class="glow"', tiles)
        self.assertNotIn("linearGradient", tiles)
        self.assertIn("+ close(reason: Text): void", tiles)
        box = (0.0, 0.0, 220.0, 98.0)
        other = {"key": "n", "role": "shape", "shape": "rectangle", "label": "Plain", "at": [300, 0], "size": [100, 50]}
        both = drawn.paint([read([ACCOUNT], "here")[0], other], (0.0, 0.0), {}, default_metrics(), "over", look="tiles")[0]
        self.assertIn("+ close(reason: Text): void", both)
        self.assertIn('class="glow"', both)  # the box beside it is still a tile
        own = {o.key: o for o in drawn.scene(read([ACCOUNT, other], "here"), (0.0, 0.0), {}, look="tiles")}
        self.assertEqual((own["class-1"].look, own["class-1"].icon, own["class-1"].shadow, own["class-1"].tint),
                         ("illustrated", "", True, ()))
        self.assertEqual(own["class-1"].box, box)
        self.assertEqual(own["n"].look, "tiles")

    def test_the_slide_and_the_page_take_a_class(self) -> None:
        from terrane.draw.dml import slide_shapes
        from terrane.draw.svg import Scene
        from terrane.render_drawio import diagram_xml
        own = tuple(drawn.scene(read([ACCOUNT, OWNER], "here"), (0.0, 0.0), {}))
        scene = Scene((0.0, 0.0, 600.0, 120.0), [], [], [], True, "own", own)
        self.assertIn("Account", "".join(slide_shapes(scene, (0.5, 1.0, 12.8, 7.0), 2)))
        self.assertIn("Account", diagram_xml(scene))


class TestRelations(unittest.TestCase):
    """A relationship is said by its name, and drawn as the ordinary line
    that name stands for: its heads, its dash and its end words worked out
    once, where a line enters the painters, while the file keeps the name."""

    def test_each_relation_has_its_heads_and_its_dash(self) -> None:
        for relation, (heads, dash) in WANT.items():
            with self.subTest(relation=relation):
                got = as_line(dict(KEEP, relation=relation))
                self.assertEqual(got["heads"], heads)
                self.assertEqual(got["look"]["line"], dash or "solid")
                self.assertEqual(got["labels"], {})
                self.assertFalse(RELATION_KEYS & set(got))
        navigable = dict(KEEP, relation="association", navigable=True)
        self.assertEqual(as_line(navigable)["heads"], {"start": "none", "end": "open-arrow"})
        self.assertEqual(as_line(dict(navigable, navigable=False))["heads"], {"start": "none", "end": "none"})

    def test_an_ends_words_are_its_role_then_how_many(self) -> None:
        self.assertEqual(as_line(LINE)["labels"], {"start": "1", "end": "owner 0..*"})
        self.assertEqual(as_line(dict(LINE, roles={"start": "whole"}, multiplicity={"end": "*"}))["labels"],
                         {"start": "whole", "end": "*"})
        # Its own name stays its middle's words.
        self.assertEqual(as_line(dict(LINE, label="holds"))["label"], "holds")

    def test_the_file_keeps_the_relation_and_any_other_line_is_left_alone(self) -> None:
        line = dict(LINE, look={"fill": "accent", "weight": "l"})
        before = repr(line)
        got = as_line(line)
        self.assertEqual(repr(line), before)
        self.assertEqual(got["look"], {"fill": "accent", "weight": "l", "line": "solid"})
        plain = {"key": "l", "role": "line", "from": "a", "to": "b", "heads": {"end": "dot"}}
        self.assertIs(as_line(plain), plain)

    def test_the_loop_leaves_the_right_side_and_comes_in_at_the_top(self) -> None:
        self.assertEqual(self_loop((0, 0, 200, 100)), [(200, 25), (236, 25), (236, -30), (150, -30), (150, 0)])
        self.assertEqual(self_loop((10, 20, 110, 60)), [(110, 30), (146, 30), (146, -10), (85, -10), (85, 20)])

    def test_the_picture_draws_the_diamond_at_the_whole(self) -> None:
        items = read([ACCOUNT, OWNER, LINE], "here")
        svg, _ = drawn.paint(items, (0.0, 0.0), {}, default_metrics(), "over")
        line = svg[svg.index('data-key="line-1"'):]
        # The filled diamond's tip is on class-1's right side, the line's
        # start; nothing at class-2's end.
        tips = re.findall(r'<path d="M([\d.]+) ([\d.]+)[^"]* Z" fill="%s"/>' % drawn.line_ink(LINE), line)
        self.assertEqual([float(x) for x, _y in tips], [220.0])
        self.assertNotIn("stroke-dasharray", line.split("</g>")[0])
        for words in (">1</text>", ">owner 0..*</text>"):
            self.assertIn(words, line)
        dashed, _ = drawn.paint(read([ACCOUNT, OWNER, dict(KEEP, relation="dependency")], "here"), (0.0, 0.0), {},
                                default_metrics(), "over")
        self.assertIn('stroke-dasharray="6 4"', dashed)

    def test_every_painter_sees_the_same_line(self) -> None:
        items = read([ACCOUNT, OWNER, LINE], "here")
        own = {o.key: o for o in drawn.scene(items, (0.0, 0.0), {})}["line-1"]
        self.assertEqual((own.heads, own.dashed, own.labels, own.label),
                         (("made-of", "none"), False, (("end", "owner 0..*"), ("start", "1")), ""))
        dep = {o.key: o for o in drawn.scene(read([ACCOUNT, OWNER, dict(KEEP, relation="realization")], "here"),
                                             (0.0, 0.0), {})}["line-1"]
        self.assertEqual((dep.heads, dep.dashed), (("none", "inherits"), True))

    def test_a_composition_of_a_class_to_itself_loops(self) -> None:
        from terrane.draw.svg import render_svg

        loop = dict(LINE, to="class-1")
        items = read([ACCOUNT, loop], "here")
        want = self_loop((0.0, 0.0, 220.0, 98.0))
        own = {o.key: o for o in drawn.scene(items, (0.0, 0.0), {})}["line-1"]
        self.assertEqual(list(own.points), want)
        self.assertEqual(own.heads, ("made-of", "none"))
        svg, taken = drawn.paint(items, (0.0, 0.0), {}, default_metrics(), "over")
        line = svg[svg.index('data-key="line-1"'):]
        # A square line with sharp turns, stopped at the diamond's base.
        self.assertIn('<path d="M232 24.5 L256 24.5 L256 -30 L165 -30 L165 0" fill="none"', line)
        self.assertIn('<path d="M220 24.5 ', line)
        self.assertLessEqual(min(b[1] for b in taken), -30)
        self.assertGreaterEqual(max(b[2] for b in taken), 256)
        scenes: list = []
        render_svg({"view_id": "loop", "title": "Loop", "elements": [], "annotations": items}, scene_out=scenes)
        x1, y1, x2, y2 = scenes[0].extent
        self.assertLessEqual(y1, -30)
        self.assertGreaterEqual(x2, 256)
        # A line to itself that names no relation is drawn as it was.
        plain = {o.key: o for o in drawn.scene(read([ACCOUNT, {"key": "line-1", "role": "line", "from": "class-1",
                                                               "to": "class-1"}], "here"), (0.0, 0.0), {})}["line-1"]
        self.assertNotEqual(list(plain.points), want)


#: Lines whose end words must keep clear: straight across, straight up and
#: down, a slant, square, a loop and a slant short enough to crowd them.
CUSTOMER = {"key": "class-3", "role": "shape", "shape": "class", "label": "Customer", "at": [0, 300],
            "size": [200, 80], "attributes": [{"name": "name", "type": "Text"}]}
WORDY = {"roles": {"start": "buyer", "end": "orders"}, "multiplicity": {"start": "1", "end": "0..*"}}
CLEAR = {
    "across": [ACCOUNT, OWNER, dict(KEEP, relation="aggregation", **WORDY)],
    "down": [ACCOUNT, CUSTOMER, dict(KEEP, to="class-3", relation="aggregation", **WORDY)],
    "up": [ACCOUNT, CUSTOMER, dict(KEEP, **{"from": "class-3", "to": "class-1"}, relation="composition", **WORDY)],
    "slant": [ACCOUNT, dict(OWNER, at=[400, 300]), dict(KEEP, relation="association", navigable=True, **WORDY)],
    "slant back": [ACCOUNT, dict(OWNER, at=[400, 300]),
                   dict(KEEP, **{"from": "class-2", "to": "class-1"}, relation="composition", **WORDY)],
    "square": [ACCOUNT, dict(OWNER, at=[400, 300]), dict(KEEP, relation="composition", route="square", **WORDY)],
    "loop": [ACCOUNT, dict(KEEP, to="class-1", relation="composition", **WORDY)],
    "close": [ACCOUNT, dict(OWNER, at=[300, 20]), dict(KEEP, relation="composition", **WORDY)],
}


class TestEndWords(unittest.TestCase):
    """A relationship's role and multiplicity are set as UML sets them:
    plain words in the caption's ink beside the line, next to the class,
    clear of the line, its heads and both classes. The middle's words and
    every other line's end words are tags as before."""

    def placed(self, items: list):
        from terrane.uml import end_words
        items = read(items, "here")
        own = {o.key: o for o in drawn.scene(items, (0.0, 0.0), {})}
        line = own["line-1"]
        boxes = (own[line.source].box, own[line.target].box)
        m = default_metrics()
        size = 11.0
        words = end_words(list(line.points), boxes, dict(line.labels), size,
                          lambda t, s: m.width(t, "Geist", 400, s))
        return line, boxes, words

    def test_they_are_clear_of_the_line_its_heads_and_the_classes(self) -> None:
        from terrane.uml import _crosses, _overlaps
        for name, items in CLEAR.items():
            with self.subTest(line=name):
                line, boxes, words = self.placed(items)
                pts = list(line.points)
                self.assertEqual([w[0] for w in words], ["start", "end"])
                for place, said, box in words:
                    for b in boxes:
                        self.assertFalse(_overlaps(box, b), (place, box, b))
                    for p, q in zip(pts, pts[1:]):
                        self.assertFalse(_crosses(p, q, box), (place, box, p, q))
                    # A head reaches 12 along the line from its end and 4.5
                    # either side of it.
                    for tip, toward in ((pts[0], pts[1]), (pts[-1], pts[-2])):
                        d = math.dist(tip, toward)
                        ux, uy = (toward[0] - tip[0]) / d, (toward[1] - tip[1]) / d
                        for off in (-4.5, 0.0, 4.5):
                            p = (tip[0] - uy * off, tip[1] + ux * off)
                            q = (p[0] + ux * 12, p[1] + uy * 12)
                            self.assertFalse(_crosses(p, q, box), (place, box, p, q))
                    # Next to its own class, not across the sheet from it.
                    own = boxes[0] if place == "start" else boxes[1]
                    gap = max(own[0] - box[2], box[0] - own[2], own[1] - box[3], box[1] - own[3], 0)
                    self.assertLess(gap, 40, (place, box, own))

    def test_over_a_stretch_across_and_right_of_one_up_or_down(self) -> None:
        from terrane.uml import END_WORDS_OFF
        line, _boxes, words = self.placed(CLEAR["across"])
        start = dict((w[0], w[2]) for w in words)["start"]
        self.assertLessEqual(start[3], line.points[0][1] - END_WORDS_OFF + 1e-9)
        self.assertGreaterEqual(start[0], line.points[0][0])
        line, _boxes, words = self.placed(CLEAR["down"])
        start = dict((w[0], w[2]) for w in words)["start"]
        self.assertGreater(start[0], line.points[0][0])
        self.assertGreaterEqual(start[1], line.points[0][1])

    def test_the_picture_sets_them_plain_and_others_as_tags(self) -> None:
        items = read([ACCOUNT, OWNER, dict(LINE, label="holds")], "here")
        svg, taken = drawn.paint(items, (0.0, 0.0), {}, default_metrics(), "over")
        line = svg[svg.index('data-key="line-1"'):]
        for said in ("1", "owner 0..*"):
            self.assertRegex(line, r'<text x="[\d.]+" y="[\d.]+" font-size="11" font-weight="400" fill="%s">%s</text>'
                             % (drawn.CAPTION_INK, re.escape(said)))
        # The name in the middle keeps its tag, and only it has one.
        self.assertEqual(line.count("<rect"), 1)
        self.assertIn(">holds</text>", line)
        _line, _boxes, words = self.placed([ACCOUNT, OWNER, LINE])
        for _place, _said, box in words:
            self.assertTrue(any(t == box for t in taken), box)
        # A line that is no relationship keeps its tags at a share in.
        plain = {k: v for k, v in LINE.items() if k not in RELATION_KEYS}
        svg, _ = drawn.paint(read([ACCOUNT, OWNER, dict(plain, labels={"start": "1", "end": "n"})], "here"),
                             (0.0, 0.0), {}, default_metrics(), "over")
        self.assertEqual(svg[svg.index('data-key="line-1"'):].count("<rect"), 2)

    def test_a_loops_turns_are_sharp_for_every_painter(self) -> None:
        items = read([ACCOUNT, dict(LINE, to="class-1", turns="rounded", route="curved")], "here")
        own = {o.key: o for o in drawn.scene(items, (0.0, 0.0), {})}["line-1"]
        self.assertEqual((own.turns, own.route), ("", "straight"))

    def test_a_name_that_is_no_relation_is_a_plain_line(self) -> None:
        from terrane.uml import is_relation
        odd = dict(KEEP, relation="friend")
        self.assertIs(as_line(odd), odd)
        self.assertFalse(is_relation(odd))
        self.assertTrue(is_relation(KEEP))


class TestTheFile(unittest.TestCase):
    """What the canvas sends is what the diagram's file gives back: a class's
    words that YAML would read as something else are saved as the words
    typed, and the diagram says it is a UML one."""

    #: Words a YAML reader takes for a null, a truth, a number, a comment, a
    #: mapping and a list.
    TRICKY = ["null", "yes", "1", "#id", "a: b", "- x"]

    @classmethod
    def setUpClass(cls) -> None:
        from _fixture import REPO, Sandbox

        cls.sandbox = Sandbox()
        cls.root = cls.sandbox.__enter__()
        sys.path.insert(0, str(REPO / "80_APP" / "app"))
        import importlib

        import server as server_module

        importlib.reload(server_module)
        server_module.REPO_ROOT = cls.root
        cls.server = server_module

    @classmethod
    def tearDownClass(cls) -> None:
        cls.sandbox.__exit__(None, None, None)

    def test_words_yaml_reads_as_something_else_come_back_as_typed(self) -> None:
        tricky = self.TRICKY
        made = dict(ACCOUNT, label=tricky[0],
                    attributes=[{"name": w, "type": w, "default": w} for w in tricky],
                    operations=[{"name": w, "params": w, "type": w} for w in tricky])
        data = {"title": "Accounts", "category": "Application", "kind": "diagram", "drawing": "uml",
                "annotations": [made, dict(OWNER), dict(KEEP)]}
        saved = self.server.api_canvas_save({}, {"id": None, "data": data})
        self.assertEqual(saved["errors"], [])
        back = self.server.api_view({"id": [saved["id"]]}, {})["data"]
        self.assertEqual(back["drawing"], "uml")
        got = back["annotations"][0]
        self.assertEqual(got["label"], "null")
        self.assertEqual(got["attributes"], made["attributes"])
        self.assertEqual(got["operations"], made["operations"])
        for row in got["attributes"] + got["operations"]:
            self.assertTrue(all(isinstance(v, str) for v in row.values()), row)
        self.assertEqual(back["annotations"][1:], [OWNER, KEEP])

    def test_an_enumerations_values_come_back_as_typed(self) -> None:
        made = {"key": "class-3", "role": "shape", "shape": "class", "label": "State", "kind": "enum",
                "at": [0, 200], "size": [160, 80], "values": list(self.TRICKY)}
        data = {"title": "States", "category": "Application", "kind": "diagram", "drawing": "uml",
                "annotations": [made]}
        saved = self.server.api_canvas_save({}, {"id": None, "data": data})
        back = self.server.api_view({"id": [saved["id"]]}, {})["data"]["annotations"][0]
        self.assertEqual(back["values"], self.TRICKY)
        self.assertEqual(back["kind"], "enum")


class TestThePanel(unittest.TestCase):
    """`canvas/uml-panel.js` offers what the file may say and no more: the
    four kinds, the four visibilities, a member's own keys, the kinds' names
    as the toolbar and Add say them; and it borrows the canvas's helpers
    rather than keeping copies of them."""

    WEB = Path(__file__).resolve().parents[2] / "80_APP" / "web"

    def setUp(self) -> None:
        self.panel = (self.WEB / "canvas" / "uml-panel.js").read_text(encoding="utf-8")
        self.canvas = (self.WEB / "canvas" / "canvas.js").read_text(encoding="utf-8")

    def block(self, name: str) -> str:
        start = self.panel.index("var %s = [" % name)
        return self.panel[start:self.panel.index("];", start)]

    def test_it_offers_the_files_words(self) -> None:
        from terrane import uml

        kinds = re.findall(r'\["(\w+)", "([\w ]+)"\]', self.block("KIND_WORDS"))
        self.assertEqual(tuple(k for k, _ in kinds), KINDS)
        self.assertEqual([w for _, w in kinds], ["Class", "Interface", "Abstract class", "Enumeration"])
        marks = dict(re.findall(r'\["(\w+)", "(.)", "\w+"\]', self.block("VISIBLE")))
        self.assertEqual(marks, VISIBILITY)
        for name, allowed in (("ATTRIBUTE_COLUMNS", uml._ATTRIBUTE_KEYS), ("OPERATION_COLUMNS", uml._OPERATION_KEYS)):
            with self.subTest(columns=name):
                self.assertEqual(set(re.findall(r'key: "(\w+)"', self.block(name))), set(allowed))
        # The toolbar's menu and Add place the same four, named alike.
        starters = self.canvas[self.canvas.index("    uml: ["):self.canvas.index("    sequence: [")]
        self.assertEqual(re.findall(r'\["Classes", "([\w ]+)"', starters), [w for _, w in kinds])
        self.assertEqual(re.findall(r'kind: "(\w+)"', starters), ["interface", "abstract", "enum"])

    def test_it_borrows_the_canvass_helpers(self) -> None:
        for own in ("function el(", "function section(", "function svgIcon("):
            self.assertNotIn(own, self.panel)
        self.assertIn("window.TerraneUmlPanel.use({ el: el, svgIcon: svgIcon, section: section,", self.canvas)

    def test_a_kind_changed_takes_the_rows_it_cannot_hold_in_the_same_change(self) -> None:
        # The file of an enumeration with attributes does not read, and two
        # changes would be two steps for Undo.
        self.assertIn('if (to === "enum") { patch.attributes = null; patch.operations = null; } else patch.values = null;',
                      self.panel)

    def test_a_relationship_is_picked_by_the_files_names(self) -> None:
        words = re.findall(r'\["(\w+)", "(\w+)"\]', self.block("RELATION_WORDS"))
        self.assertEqual(tuple(r for r, _ in words), RELATIONS)
        self.assertEqual([w for _, w in words], [r.capitalize() for r in RELATIONS])
        self.assertEqual(re.findall(r'"([\d.*]+)"', self.block("MULTIPLICITIES")), ["1", "0..1", "0..*", "1..*"])
        # Which way each is dragged, in the toolbar's words.
        hints = self.canvas[self.canvas.index("var RELATION_HINTS = {"):]
        hints = dict(re.findall(r'(\w+): "([^"]+)"', hints[:hints.index("};")]))
        self.assertEqual(hints, {
            "association": "Drag from one class to the other.", "aggregation": "Drag from the whole to its part.",
            "composition": "Drag from the whole to its part.", "inheritance": "Drag from the child to its parent.",
            "realization": "Drag from the class to the interface it realizes.",
            "dependency": "Drag from the class that uses to the one it uses."})

    def test_a_change_to_a_relationship_goes_through_relation_patch(self) -> None:
        # Every panel and the paint brush send their changes through update;
        # the line's own panel never shows a relationship its heads or dash.
        engine = (self.WEB / "canvas" / "engine.js").read_text(encoding="utf-8")
        update = engine[engine.index("  function update(key, patch) {"):]
        self.assertIn("if (cell.isEdge()) patch = window.TerraneUml.relationPatch(a, patch);",
                      update[:update.index("\n  }\n")])
        self.assertIn("lineDetails(own, a, key, look, change, keysLine, redo, true);", self.canvas)

    def test_a_table_is_edited_as_rows_of_its_lines(self) -> None:
        # Name, type, a key of none, pk or fk, and the rest under Also; a
        # line that does not read so is one wide field holding it whole.
        columns = self.block("COLUMN_COLUMNS")
        self.assertEqual(re.findall(r'key: "(\w+)"', columns), ["name", "type", "key", "rest", "whole"])
        self.assertIn('choices: [["", "none"], ["pk", "pk"], ["fk", "fk"]]', columns)
        self.assertIn('say: "also", placeholder: "not null", rare: true', columns)
        self.assertIn('label: "Column", add: "+ Add column"', self.panel)
        # The panel goes to an entity on a diagram of any kind, and its
        # words box goes: the rows hold its lines.
        details = self.canvas[self.canvas.index("  function canvasOwnDetails("):self.canvas.index("  function umlKindWord(")]
        self.assertIn('var table = a.role === "shape" && a.shape === "entity";', details)
        self.assertIn("window.TerraneUmlPanel.tablePanel(a, key, change)", details)
        style = self.canvas[self.canvas.index("  function styleTab("):]
        style = style[:style.index("\n  }\n")]
        self.assertIn("table ? [] : [wordsBox(a, key)]", style)
        self.assertNotIn("each line after it, an attribute", style)


class TestTheCanvasSaysTheSame(unittest.TestCase):
    """`canvas/uml.js`, run whole in a page with nothing else on it, says
    what this module says: each member's text, each height, and which
    relationships UML has. The canvas sets a class's height from the same
    numbers without measuring a word, so a class drawn there is the height
    the picture gives it."""

    UML_JS = Path(__file__).resolve().parents[2] / "80_APP" / "web" / "canvas" / "uml.js"
    MARKED = {"key": "m", "role": "shape", "shape": "class", "label": "<b>x</b>",
              "attributes": [{"name": "it's \"quoted\"", "type": "Größe", "static": True}],
              "operations": [{"name": "Größe", "params": "<i>", "abstract": True, "visibility": "protected"}]}
    CLASSES = [ACCOUNT, OWNER, {"shape": "class"},
               {"shape": "class", "kind": "enum", "label": "State", "values": ["OPEN", "HELD", "SHUT"]},
               dict(ACCOUNT, look={"text": "s"}), dict(ACCOUNT, look={"text": "m"}), dict(ACCOUNT, look={"text": "l"}),
               dict(OWNER, kind="abstract", operations=[{"name": "draw", "abstract": True}]), MARKED]

    def run_js(self, body: str) -> object:
        import json

        from terrane.draw.browser import Chrome, browser_path

        if not browser_path():
            self.skipTest("no browser on this machine")
        source = self.UML_JS.read_text(encoding="utf-8")
        with Chrome() as chrome:
            page = chrome.page("about:blank")
            return json.loads(page.evaluate("(function () {\n%s\nvar U = window.TerraneUml;\n%s\n})()" % (source, body)))

    def test_the_rows_heights_and_misfits_are_the_engines(self) -> None:
        import json

        from terrane import uml

        cases = [[r, a, b, s] for r in RELATIONS for a in KINDS for b in KINDS for s in (False, True)]
        self.assertEqual(len(cases), 192)
        got = self.run_js(
            "var classes = %s, cases = %s;\n"
            "return JSON.stringify({\n"
            "  words: [U.KINDS, U.VISIBILITY, U.RELATIONS],\n"
            "  members: classes.map(function (c) { return (c.attributes || []).map(function (m) {\n"
            "    return U.memberText(m, false); }).concat((c.operations || []).map(function (m) {\n"
            "    return U.memberText(m, true); })); }),\n"
            "  rows: classes.map(function (c) { var r = U.classRows(c); return [r.stereotype, r.parts]; }),\n"
            "  heights: classes.map(function (c) { return [U.classHeight(c), U.bandHeight(c),\n"
            "    U.compartmentHeights(c), U.rowHeight(c)]; }),\n"
            "  misfits: cases.map(function (c) { return U.misfit(c[0], c[1], c[2], c[3]); })\n"
            "});" % (json.dumps(self.CLASSES), json.dumps(cases)))
        self.assertEqual(got["words"], [list(KINDS), VISIBILITY, list(RELATIONS)])
        self.assertEqual(got["members"], [[member_text(m) for m in c.get("attributes") or []]
                                          + [member_text(m, True) for m in c.get("operations") or []]
                                          for c in self.CLASSES])
        self.assertEqual(got["rows"], [list(class_rows(c)) for c in self.CLASSES])
        self.assertEqual(got["heights"], [[class_height(c), uml.band_height(c), uml.compartment_heights(c),
                                           uml.row_height(c)] for c in self.CLASSES])
        self.assertEqual(got["misfits"], [misfit(*c) for c in cases])
        self.assertTrue(any(got["misfits"]) and not all(got["misfits"]))

    def test_the_label_shows_markup_as_typed(self) -> None:
        import json

        got = self.run_js(
            "var c = %s, div = document.createElement('div');\n"
            "div.innerHTML = U.classLabel(c, 220);\n"
            "return JSON.stringify({html: U.classLabel(c, 220), text: div.textContent,\n"
            "  bold: div.querySelectorAll('b, i').length,\n"
            "  under: [].map.call(div.querySelectorAll('[data-row]'), function (r) {\n"
            "    return [r.textContent, r.style.textDecoration, r.style.fontStyle]; })});" % json.dumps(self.MARKED))
        self.assertIn("&lt;b&gt;", got["html"])
        self.assertNotIn("<b>", got["html"])
        self.assertEqual(got["bold"], 0)
        for typed in ("<b>x</b>", "+ it's \"quoted\": Größe", "# Größe(<i>)"):
            self.assertIn(typed, got["text"])
        self.assertEqual(got["under"], [["+ it's \"quoted\": Größe", "underline", ""],
                                        ["# Größe(<i>)", "", "italic"]])

    def test_the_natural_width_is_the_widest_row_held_to_120_and_360(self) -> None:
        import json

        # Every character an eighth of its size wide at 400 and a quarter at
        # 700, so the widest is worked out by hand.
        got = self.run_js(
            "var m = function (t, size, weight) { return t.length * size * (weight === 700 ? 0.25 : 0.125); };\n"
            "return JSON.stringify([U.naturalWidth(%s, m), U.naturalWidth(%s, m), U.naturalWidth(%s, m)]);"
            % (json.dumps({"shape": "class", "label": "A"}),
               json.dumps({"shape": "class", "label": "A", "attributes": [{"name": "x" * 400}]}),
               json.dumps(dict(ACCOUNT, attributes=[{"name": "y" * 148}]))))
        # "+ " and 148 letters at 11 an eighth wide: 206.25, 10 either side, up.
        self.assertEqual(got, [120, 360, 227])

    def test_the_name_is_in_ink_on_its_band_whatever_the_fill(self) -> None:
        # The band keeps its own pale color, so a deep fill's white words
        # there could not be read; the rows lie on the fill and take its ink.
        import json

        from terrane.annotations import WORDS_ON

        for fill in ("accent", "rose-deep"):
            item = dict(ACCOUNT, look={"fill": fill})
            with self.subTest(fill=fill):
                svg = TestThePicture.svg(self, item)
                self.assertRegex(svg, r'fill="%s"[^>]*>Account<' % drawn.INK)
                self.assertRegex(svg, r'fill="%s"[^>]*>- accountId: UUID<' % WORDS_ON[fill])
                got = self.run_js(
                    "var div = document.createElement('div'); div.innerHTML = U.classLabel(%s, 220);\n"
                    "var row = div.querySelector('[data-row]'), name = [].filter.call(div.querySelectorAll('div'),\n"
                    "  function (d) { return d.textContent === 'Account' && !d.children.length; })[0];\n"
                    "return JSON.stringify([name.style.color, row.style.color]);" % json.dumps(item))
                rgb = [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in (drawn.INK, WORDS_ON[fill])]
                self.assertEqual(got, ["rgb(%d, %d, %d)" % c for c in rgb])

    def test_the_inks_are_the_pictures(self) -> None:
        from terrane.annotations import TEXT_SIZES, WORDS_ON

        got = self.run_js("return JSON.stringify([U.WORDS_ON, U.INK, U.CAPTION_INK, U.TEXT_SIZES]);")
        self.assertEqual(got, [WORDS_ON, drawn.INK, drawn.CAPTION_INK, TEXT_SIZES])

    def test_a_relation_is_the_same_line_on_the_canvas(self) -> None:
        import json

        lines = [dict(KEEP, relation=r) for r in RELATIONS] + [
            LINE, dict(LINE, label="holds", look={"fill": "accent"}),
            dict(KEEP, relation="association", navigable=True, roles={"start": "whole"}, multiplicity={"end": "*"}),
            {"key": "l", "role": "line", "from": "a", "to": "b", "heads": {"end": "dot"}, "look": {"line": "dotted"}}]
        boxes = [[0, 0, 200, 100], [10, 20, 110, 60], [-40.5, 7, 81, 93.25]]
        got = self.run_js(
            "var lines = %s, before = JSON.stringify(lines);\n"
            "return JSON.stringify({lines: lines.map(U.asLine), kept: JSON.stringify(lines) === before,\n"
            "  same: U.asLine(lines[lines.length - 1]) === lines[lines.length - 1],\n"
            "  loops: %s.map(U.selfLoop)});" % (json.dumps(lines), json.dumps(boxes)))
        self.assertEqual(got["lines"], [as_line(line) for line in lines])
        self.assertTrue(got["kept"])
        self.assertTrue(got["same"])
        self.assertEqual(got["loops"], [[list(p) for p in self_loop(tuple(b))] for b in boxes])

    def test_a_change_to_a_relationship_is_one_the_file_can_say(self) -> None:
        # engine.update takes every change to a line through relationPatch:
        # what the relation draws is dropped, words a new relation cannot
        # have go in the same change, and Swap turns the end words round.
        import json

        association = dict(KEEP, relation="association", navigable=True, roles={"start": "buyer"})
        cases = [
            (LINE, {"heads": {"end": "dot"}, "ends": "both", "labels": {"start": "x"},
                    "look": {"line": "dashed", "fill": "accent"}}),
            (LINE, {"look": {"line": "dotted"}}),
            (LINE, {"relation": "inheritance"}),
            (association, {"relation": "aggregation"}),
            (association, {"relation": "dependency"}),
            (LINE, {"swap": True}),
            (dict(LINE, roles={"start": "whole"}), {"swap": True, "multiplicity": {"end": "2..4"}}),
        ]
        plain = {"key": "l", "role": "line", "from": "a", "to": "b"}
        got = self.run_js(
            "var cases = %s, plain = %s, patch = {heads: {end: 'dot'}};\n"
            "return JSON.stringify({patches: cases.map(function (c) { return U.relationPatch(c[0], c[1]); }),\n"
            "  same: U.relationPatch(plain, patch) === patch});" % (json.dumps(cases), json.dumps(plain)))
        self.assertEqual(got["patches"], [
            {"look": {"fill": "accent"}},
            {},
            {"relation": "inheritance", "roles": None, "multiplicity": None},
            {"relation": "aggregation", "navigable": None},
            {"relation": "dependency", "roles": None, "navigable": None},
            {"swap": True, "roles": {"start": "owner"}, "multiplicity": {"start": "0..*", "end": "1"}},
            {"swap": True, "roles": {"end": "whole"}, "multiplicity": {"start": "2..4"}},
        ])
        self.assertTrue(got["same"])
        # Each line as the change leaves it reads: none says what the reader
        # refuses on a relationship.
        for (line, _), patch in zip(cases, got["patches"]):
            after = {k: v for k, v in dict(line, **patch).items() if v is not None and k != "swap"}
            with self.subTest(patch=patch):
                read([ACCOUNT, OWNER, after], "here")

    def test_the_canvas_saves_a_relation_as_the_file_said_it(self) -> None:
        # The canvas draws from asLine but writes from the item it keeps:
        # no heads, labels or dash of the relation's are written back.
        import json

        from terrane.draw.browser import Chrome, browser_path

        if not browser_path():
            self.skipTest("no browser on this machine")
        engine = (self.UML_JS.parent / "engine.js").read_text(encoding="utf-8")
        source = "function savedLine(" + engine.split("  function savedLine(", 1)[1].split("\n  }\n", 1)[0] + "\n}"
        cases = [LINE, dict(KEEP, relation="association", navigable=False, look={"fill": "accent"}),
                 dict(KEEP, relation="dependency", route="square", turns="rounded")]
        with Chrome() as chrome:
            page = chrome.page("about:blank")
            got = json.loads(page.evaluate(
                "(function () {\nfunction copy(v) { return JSON.parse(JSON.stringify(v)); }\n%s\n"
                "return JSON.stringify(%s.map(savedLine)); })()" % (source, json.dumps(cases))))
        for line, saved in zip(cases, got):
            with self.subTest(relation=line["relation"]):
                # Its key, role and ends are the model's cells, and its look
                # every item's, written beside these.
                beside = {k: line[k] for k in ("key", "role", "from", "to", "look") if k in line}
                self.assertEqual(dict(saved, **beside), line)


    def test_the_end_words_sit_where_the_engine_puts_them(self) -> None:
        import json

        from terrane import uml

        # Every character half its size wide, so the page measures as here.
        cases = []
        for items in CLEAR.values():
            line, boxes, _words = TestEndWords.placed(self, items)
            cases.append([[list(p) for p in line.points], [list(b) for b in boxes], dict(line.labels)])
        cases.append([[[0, 0], [100, 0]], [None, None], {"start": "1", "end": "0..*"}])
        got = self.run_js(
            "var cases = %s, m = function (t, s) { return t.length * s * 0.5; };\n"
            "return JSON.stringify({words: cases.map(function (c) {\n"
            "  return U.endWords(c[0], c[1], c[2], 11, m).map(function (w) { return [w.place, w.words, w.box]; });\n"
            "}), numbers: [U.END_WORDS_ALONG, U.END_WORDS_OFF], odd: U.asLine(%s), related: [U.isRelation(%s),\n"
            "  U.isRelation(%s)]});" % (json.dumps(cases), json.dumps(dict(KEEP, relation="friend")),
                                        json.dumps(dict(KEEP, relation="friend")), json.dumps(KEEP)))
        want = [[[place, said, list(box)] for place, said, box in
                 uml.end_words([tuple(p) for p in c[0]], tuple(tuple(b) if b else None for b in c[1]), c[2], 11,
                               lambda t, s: len(t) * s * 0.5)] for c in cases]
        self.assertEqual(got["words"], want)
        self.assertEqual(got["numbers"], [uml.END_WORDS_ALONG, uml.END_WORDS_OFF])
        self.assertEqual(got["odd"], dict(KEEP, relation="friend"))
        self.assertEqual(got["related"], [False, True])


    def test_a_tables_column_is_read_and_written_as_its_line(self) -> None:
        import json

        from terrane.draw.annotations import attribute

        lines = ["id uuid pk", "customer_id uuid fk not null", "amount decimal(12,2)",
                 "created_at timestamp with time zone not null", "email", "  id   uuid  PK ",
                 "pk id uuid", '"odd name" text', "id uuid not null fk"]
        rows = [{"name": "note", "type": "text", "key": "", "rest": ""},
                {"name": "owner_id", "type": "uuid", "key": "fk", "rest": "not null"},
                {"name": "id", "type": "", "key": "pk", "rest": ""}]
        got = self.run_js(
            "var lines = %s, rows = %s;\n"
            "var read = lines.map(U.columnOf);\n"
            "var changed = Object.assign({}, read[1], {type: 'text'});\n"
            "var odd = Object.assign({}, read[5], {rest: 'not null'});\n"
            "var whole = Object.assign({}, read[6], {whole: 'pk id bigint'});\n"
            "return JSON.stringify({read: read.map(function (c) { return [c.name, c.type, c.key, c.rest, !!c.wide]; }),\n"
            "  back: read.map(U.columnLine), changed: U.columnLine(changed), odd: U.columnLine(odd),\n"
            "  whole: U.columnLine(whole), fresh: rows.map(U.columnLine)});" % (json.dumps(lines), json.dumps(rows)))
        self.assertEqual(got["read"][:5], [["id", "uuid", "pk", "", False],
                                           ["customer_id", "uuid", "fk", "not null", False],
                                           ["amount", "decimal(12,2)", "", "", False],
                                           ["created_at", "timestamp with time zone", "", "not null", False],
                                           ["email", "", "", "", False]])
        self.assertEqual(got["read"][5], ["id", "uuid", "pk", "", False])
        # One starting with a key word, or with a quote, is one field.
        self.assertEqual([r[4] for r in got["read"][6:8]], [True, True])
        # A key after the rest is in the rest: the line reads back the same.
        self.assertEqual(got["read"][8], ["id", "uuid", "", "not null fk", False])
        # Untouched, each is written back byte for byte, odd spacing and all.
        self.assertEqual(got["back"], lines)
        self.assertEqual(got["changed"], "customer_id text fk not null")
        self.assertEqual(got["odd"], "id uuid pk not null")
        self.assertEqual(got["whole"], "pk id bigint")
        self.assertEqual(got["fresh"], ["note text", "owner_id uuid fk not null", "id pk"])
        # Each line written reads, in the picture, with the name and the key
        # the row had.
        for row, line in zip(rows, got["fresh"]):
            with self.subTest(line=line):
                name, _rest, key = attribute(line)
                self.assertEqual((name, key), (row["name"], bool(row["key"])))

    def test_a_tables_label_keeps_what_no_row_changed(self) -> None:
        import json

        label = "orders\n  id   uuid  PK \n\ncustomer_id uuid fk not null\n\"total\" money\n"
        got = self.run_js(
            "var label = %s, rows = U.tableRows(label);\n"
            "var one = rows.map(function (r) { return Object.assign({}, r); });\n"
            "one[1].type = 'bigint';\n"
            "var more = rows.concat([{name: 'paid_on', type: 'date', key: '', rest: ''}]);\n"
            "var fewer = [rows[0], rows[2]];\n"
            "var moved = [rows[1], rows[0], rows[2]];\n"
            "return JSON.stringify({rows: rows.map(function (r) { return [r.name, r.type, r.key, r.rest, r.line]; }),\n"
            "  same: U.tableLabel(label, null, rows), one: U.tableLabel(label, null, one),\n"
            "  named: U.tableLabel(label, 'order', rows), more: U.tableLabel(label, null, more),\n"
            "  fewer: U.tableLabel(label, null, fewer), moved: U.tableLabel(label, null, moved),\n"
            "  none: U.tableRows(undefined), bare: U.tableLabel('t', null, [{name: 'id', type: 'uuid', key: 'pk', rest: ''}])});"
            % json.dumps(label))
        self.assertEqual(got["rows"], [["id", "uuid", "pk", "", "  id   uuid  PK "],
                                       ["customer_id", "uuid", "fk", "not null", "customer_id uuid fk not null"],
                                       ["", "", "", "", '"total" money']])
        self.assertEqual(got["same"], label)
        # One row changed rewrites its line alone; blank lines stay where they are.
        self.assertEqual(got["one"], label.replace("customer_id uuid fk", "customer_id bigint fk"))
        self.assertEqual(got["named"], "order" + label[len("orders"):])
        # A row added goes after the last, before the blank line that ends it.
        self.assertEqual(got["more"], label[:-1] + "\npaid_on date\n")
        self.assertEqual(got["fewer"], "orders\n  id   uuid  PK \n\n\"total\" money\n")
        self.assertEqual(got["moved"], "orders\ncustomer_id uuid fk not null\n\n  id   uuid  PK \n\"total\" money\n")
        self.assertEqual(got["none"], [])
        self.assertEqual(got["bare"], "t\nid uuid pk")

    def test_a_changed_column_is_written_only_when_it_reads_back_as_it_was_typed(self) -> None:
        # `order id` and `int` read back as name `order`, type `id int`; a
        # pk typed in the type, or in the rest with the key none, read back
        # as the key. Such a row is said to be wrong, and its line kept.
        import json

        label = "orders\r\norder_id int\r\ntotal int\r\n   \r\nnote text"
        got = self.run_js(
            "var label = %s, rows = U.tableRows(label);\n"
            "function with_(i, patch) { var out = rows.map(function (r) { return Object.assign({}, r); });\n"
            "  Object.assign(out[i], patch); return out; }\n"
            "var cases = [{name: 'order id'}, {type: 'int pk'}, {rest: 'fk'}, {key: 'pk', rest: 'fk not null'},\n"
            "  {type: 'int not null'}, {name: 'pk'}, {name: ''}, {name: 'pkid'}, {type: 'varchar(fk)'}, {type: 'bigint'},\n"
            "  {key: 'pk'}, {type: 'decimal(12, 2)'}];\n"
            "return JSON.stringify({rows: rows.length, said: cases.map(function (p) {\n"
            "  var r = with_(0, p); return [U.columnWrong(r[0]), U.tableLabel(label, null, r)]; }),\n"
            "  untouched: rows.map(U.columnWrong), named: U.tableLabel(label, 'order', rows),\n"
            "  fresh: [U.columnWrong({name: 'a b', type: '', key: '', rest: ''}),\n"
            "    U.columnWrong({name: 'paid_on', type: 'date', key: '', rest: ''}),\n"
            "    U.columnWrong({name: '  ', type: '  ', key: '', rest: '  '})],\n"
            "  wide: U.columnWrong(Object.assign(U.columnOf('\"odd name\" text'), {whole: 'pk id'}))});"
            % json.dumps(label))
        self.assertEqual(got["rows"], 3)
        line = "A column's name is one word."
        keyed = "pk and fk are set with the key."
        kept = label
        want = [(line, kept), (keyed, kept), (keyed, kept), (keyed, kept),
                ("Not null goes under Also, after the type.", kept), (keyed, kept), ("A column needs a name.", kept),
                ("", label.replace("order_id int", "pkid int")), ("", label.replace("order_id int", "order_id varchar(fk)")),
                ("", label.replace("order_id int", "order_id bigint")), ("", label.replace("order_id int", "order_id int pk")),
                ("", label.replace("order_id int", "order_id decimal(12, 2)"))]
        self.assertEqual([tuple(s) for s in got["said"]], want)
        # A changed row keeps the line ending it had; the spaces-only line stays.
        self.assertIn("orders\r\norder_id bigint\r\ntotal int\r\n   \r\nnote text", [s[1] for s in got["said"]])
        self.assertEqual(got["untouched"], ["", "", ""])
        self.assertEqual(got["named"], "order" + label[len("orders"):])
        self.assertEqual(got["fresh"], [line, "", ""])
        # A line held whole is the person's to write as they like.
        self.assertEqual(got["wide"], "")


#: PowerPoint's and draw.io's namespaces, for reading what the exports write.
NS = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
WRAP = "<r xmlns:p='%s' xmlns:a='%s' xmlns:r='r'>%%s</r>" % (NS["p"], NS["a"])
SLIDE = (0.5, 1.0, 12.8, 7.0)
#: A class with every kind of member, and a name and a type that look like markup.
DRESSED = dict(ACCOUNT, label="Box<b>",
               attributes=[{"name": "count", "static": True}, {"name": "orders", "type": "List<Order>"}],
               operations=[{"name": "open", "abstract": True}, {"name": "shut"}])
ABSTRACT = dict(OWNER, key="class-3", kind="abstract", label="Shape", at=[400, 200])


class TestTheSlideAndThePage(unittest.TestCase):
    """A class on the slide is a group of boxes and its rows as words; on
    the draw.io page it is draw.io's own class shape, a swimlane with a cell
    for each member. Their heights are `terrane.uml`'s, not measured."""

    def scene(self, items: list, look: str = "illustrated"):
        from terrane.draw.svg import Scene
        own = tuple(drawn.scene(read(items, "here"), (0.0, 0.0), {}, look=look))
        return Scene((0.0, 0.0, 600.0, 330.0), [], [], [], True, "own", own), {o.key: o for o in own}

    def slide(self, scene) -> list:
        from terrane.draw import dml
        return [ET.fromstring(WRAP % xml)[0] for xml in dml.slide_shapes(scene, SLIDE, 2)]

    def group(self, scene, key: str):
        found = [e for e in self.slide(scene) if e.tag.endswith("}grpSp")
                 and e.find("p:nvGrpSpPr/p:cNvPr", NS).get("name") == "Class %s" % key]
        self.assertEqual(len(found), 1)
        return found[0]

    def named(self, group) -> dict:
        return {sp.find("p:nvSpPr/p:cNvPr", NS).get("name"): sp for sp in group.findall("p:sp", NS)}

    def words(self, sp) -> list:
        return ["".join(t.text or "" for t in p.iter("{%s}t" % NS["a"])) for p in sp.iter("{%s}p" % NS["a"])]

    def test_a_scene_carries_the_rows_and_the_room_they_take(self) -> None:
        _scene, own = self.scene([ACCOUNT, OWNER, ABSTRACT, LINE])
        account = own["class-1"]
        self.assertEqual(account.compartments, (("- accountId: UUID", "+ openedOn: Date = today"),
                                                ("+ close(reason: Text): void",)))
        self.assertEqual((account.stereotype, own["class-2"].stereotype, own["class-3"].stereotype),
                         ("", "«interface»", "«abstract»"))
        # An interface with no rows has its two compartments all the same.
        self.assertEqual(own["class-2"].compartments, ((), ()))
        item = read([ACCOUNT], "here")[0]
        self.assertEqual(account.tiers, tuple([uml.band_height(item)] + uml.compartment_heights(item)))
        self.assertAlmostEqual((account.size - drawn.CAPTION_STEP) * uml.ROW_LEADING, uml.row_height(item))
        # Anything else is as it was.
        plain = {o.key: o for o in drawn.scene(read([{"key": "n", "role": "shape", "label": "Plain", "at": [0, 0],
                                                       "size": [100, 50]}], "here"), (0.0, 0.0), {})}["n"]
        self.assertEqual((plain.compartments, plain.stereotype, plain.tiers, plain.row_marks, plain.end_words),
                         ((), "", (), (), ()))

    def test_the_slide_groups_a_box_its_band_and_each_compartment(self) -> None:
        from terrane.draw import dml
        scene, own = self.scene([ACCOUNT, OWNER])
        group = self.group(scene, "class-1")
        parts = self.named(group)
        self.assertEqual(list(parts), ["Shape class-1", "Shape class-1~band", "Shape class-1~c0", "Shape class-1~c1"])
        self.assertEqual(self.words(parts["Shape class-1~band"]), ["Account"])
        self.assertEqual(self.words(parts["Shape class-1~c0"]), ["- accountId: UUID", "+ openedOn: Date = today"])
        self.assertEqual(self.words(parts["Shape class-1~c1"]), ["+ close(reason: Text): void"])
        # The room each takes is terrane.uml's, from the sheet's scale.
        sheet = dml._Sheet(scene.extent, SLIDE)
        item = read([ACCOUNT], "here")[0]
        band, (first, second) = uml.band_height(item), uml.compartment_heights(item)
        for name, top, deep in (("~band", 0.0, band), ("~c0", band, first), ("~c1", band + first, second)):
            geometry = parts["Shape class-1" + name].find("p:spPr/a:xfrm", NS)
            self.assertEqual((int(geometry.find("a:off", NS).get("y")), int(geometry.find("a:ext", NS).get("cy"))),
                             (sheet.y(top), sheet.size(deep)), name)
        # The group stands where its box does, its children in the slide's own coordinates.
        frame = group.find("p:grpSpPr/a:xfrm", NS)
        self.assertEqual(frame.find("a:off", NS).attrib, frame.find("a:chOff", NS).attrib)
        self.assertEqual(frame.find("a:ext", NS).attrib, frame.find("a:chExt", NS).attrib)
        # The interface has its kind over its name, and two compartments with no words in them.
        owner = self.named(self.group(scene, "class-2"))
        self.assertEqual(self.words(owner["Shape class-2~band"]), ["«interface»", "Owner"])
        self.assertEqual(list(owner), ["Shape class-2", "Shape class-2~band", "Shape class-2~c0", "Shape class-2~c1"])
        self.assertEqual(self.words(owner["Shape class-2~c0"]), [""])
        # Left-aligned rows, one paragraph each.
        self.assertEqual({p.get("algn") for p in parts["Shape class-1~c0"].iter("{%s}pPr" % NS["a"])}, {"l"})

    def test_the_fill_the_shadow_and_the_names_ink(self) -> None:
        scene, own = self.scene([dict(ACCOUNT, look={"fill": "mint"}), OWNER])
        parts = self.named(self.group(scene, "class-1"))
        body, band = parts["Shape class-1"], parts["Shape class-1~band"]
        fill = lambda sp: sp.find("p:spPr/a:solidFill/a:srgbClr", NS).get("val")  # noqa: E731
        self.assertEqual(fill(band), drawn.BAND.lstrip("#").upper())
        self.assertEqual(fill(body), own["class-1"].fill.lstrip("#").upper())
        self.assertNotEqual(fill(body), fill(band))
        self.assertIsNotNone(body.find("p:spPr/a:effectLst/a:outerShdw", NS))
        self.assertIsNone(band.find("p:spPr/a:effectLst", NS))
        # The name is ink on the band whatever the fill, as in the picture.
        run = band.find(".//a:r/a:rPr", NS)
        self.assertEqual(run.find("a:solidFill/a:srgbClr", NS).get("val"), drawn.INK.lstrip("#").upper())

    def test_static_is_underlined_and_abstract_italic_on_the_slide(self) -> None:
        scene, _own = self.scene([DRESSED, ABSTRACT])
        parts = self.named(self.group(scene, "class-1"))
        runs = {"".join(t.text for t in r.iter("{%s}t" % NS["a"])): r.find("a:rPr", NS)
                for r in parts["Shape class-1~c0"].iter("{%s}r" % NS["a"])}
        runs.update({"".join(t.text for t in r.iter("{%s}t" % NS["a"])): r.find("a:rPr", NS)
                     for r in parts["Shape class-1~c1"].iter("{%s}r" % NS["a"])})
        self.assertEqual(runs["+ count"].get("u"), "sng")
        self.assertEqual(runs["+ open()"].get("i"), "1")
        for plain in ("+ orders: List<Order>", "+ shut()"):
            self.assertEqual((runs[plain].get("u"), runs[plain].get("i")), (None, None), plain)
        name = lambda key: self.named(self.group(scene, key))["Shape %s~band" % key].findall(".//a:r/a:rPr", NS)[-1]  # noqa: E731
        self.assertEqual(name("class-3").get("i"), "1")
        self.assertIsNone(name("class-1").get("i"))

    def test_markup_is_shown_as_typed_on_the_slide_and_the_page(self) -> None:
        from terrane.draw import dml
        from terrane.render_drawio import diagram_xml
        scene, _own = self.scene([DRESSED])
        xml = "".join(dml.slide_shapes(scene, SLIDE, 2))
        self.assertIn("Box&lt;b&gt;", xml)
        self.assertIn("+ orders: List&lt;Order&gt;", xml)
        self.assertNotIn("<b>", xml)
        parts = self.named(self.group(scene, "class-1"))
        self.assertEqual(self.words(parts["Shape class-1~band"]), ["Box<b>"])
        self.assertIn("+ orders: List<Order>", self.words(parts["Shape class-1~c0"]))
        page = diagram_xml(scene)
        root = ET.fromstring(page)
        cells = {c.get("id"): c for c in root.iter("mxCell")}
        objects = {o.get("id"): o for o in root.iter("UserObject")}
        # The page's value is HTML, so the angle brackets are its entities.
        self.assertEqual(cells["own-class-1-c0r1"].get("value"), "+ orders: List&lt;Order&gt;")
        self.assertIn("Box&lt;b&gt;", objects["own-class-1"].get("label"))
        self.assertNotIn("<b>", objects["own-class-1"].get("label"))

    def test_a_relationships_words_are_plain_text_shapes_where_the_picture_sets_them(self) -> None:
        from terrane.draw import dml
        scene, own = self.scene([ACCOUNT, OWNER, dict(LINE, label="holds")])
        shapes = self.slide(scene)
        names = [s.find("p:nvSpPr/p:cNvPr", NS).get("name") for s in shapes if s.tag.endswith("}sp")]
        self.assertEqual([n for n in names if n.startswith("Label")], ["Label line-1"])
        words = {s.find("p:nvSpPr/p:cNvPr", NS).get("name"): s for s in shapes if s.tag.endswith("}sp")}
        sheet = dml._Sheet(scene.extent, SLIDE)
        line = own["line-1"]
        self.assertEqual([place for place, _said, _box in line.end_words], ["start", "end"])
        for place, said, box in line.end_words:
            shape = words["Words line-1~%s" % place]
            self.assertEqual(self.words(shape), [said])
            at = shape.find("p:spPr/a:xfrm/a:off", NS)
            self.assertEqual((int(at.get("x")), int(at.get("y"))), (sheet.x(box[0]), sheet.y(box[1])))
            # No fill, no edge: words, not a tag.
            self.assertIsNotNone(shape.find("p:spPr/a:noFill", NS))
            self.assertIsNotNone(shape.find("p:spPr/a:ln/a:noFill", NS))
        self.assertEqual(self.words(words["Label line-1"]), ["holds"])
        # The whole is a diamond at the start; the class's own heads are as the line says.
        self.assertIn('<a:headEnd type="diamond"', "".join(dml.slide_shapes(scene, SLIDE, 2)))

    def test_a_line_that_is_no_relationship_keeps_its_tags(self) -> None:
        from terrane.draw import dml
        plain = {k: v for k, v in LINE.items() if k not in RELATION_KEYS}
        scene, own = self.scene([ACCOUNT, OWNER, dict(plain, labels={"start": "1", "end": "n"})])
        self.assertEqual(own["line-1"].end_words, ())
        xml = "".join(dml.slide_shapes(scene, SLIDE, 2))
        self.assertEqual(xml.count('name="Label line-1"'), 2)
        self.assertNotIn("Words line-1", xml)

    def test_the_page_draws_draw_ios_own_class_shape(self) -> None:
        from terrane.render_drawio import diagram_xml
        scene, own = self.scene([ACCOUNT, OWNER, ABSTRACT, LINE])
        root = ET.fromstring(diagram_xml(scene))
        cells = {c.get("id"): c for c in root.iter("mxCell")}
        objects = {o.get("id"): o for o in root.iter("UserObject")}
        head = objects["own-class-1"].find("mxCell")
        style = head.get("style")
        for want in ("swimlane;", "childLayout=stackLayout;", "startSize=30;", "horizontal=1;", "shadow=1;",
                     "fillColor=%s;swimlaneFillColor=%s;" % (drawn.BAND, own["class-1"].fill)):
            self.assertIn(want, style)
        self.assertEqual(objects["own-class-1"].get("label"), "Account")
        members = [c for i, c in cells.items() if c.get("parent") == "own-class-1"]
        self.assertEqual([c.get("value") for c in members if c.get("style").startswith("text;")],
                         ["- accountId: UUID", "+ openedOn: Date = today", "+ close(reason: Text): void"])
        self.assertEqual(len([c for c in members if c.get("style").startswith("line;")]), 1)
        # Stacked in order, one under the other, from under the band to the box's foot.
        down = 30.0
        for cell in members:
            geometry = cell.find("mxGeometry")
            self.assertEqual(float(geometry.get("x")), 0.0)
            self.assertAlmostEqual(float(geometry.get("y")), down, places=2, msg=cell.get("id"))
            self.assertEqual(float(geometry.get("width")), 220.0)
            down += float(geometry.get("height"))
        self.assertAlmostEqual(down, own["class-1"].box[3] - own["class-1"].box[1], delta=1.0)
        # The kind in the header with the name, in the band's ink; an abstract class's name slanted.
        label = objects["own-class-2"].get("label")
        self.assertTrue(label.startswith("<span") and "\u00abinterface\u00bb</span><br>" in label and label.endswith("Owner"), label)
        self.assertIn("<i>Shape</i>", objects["own-class-3"].get("label"))
        # The composition's diamond is at its start, its words beside the line and not boxed.
        line = objects["own-line-1"].find("mxCell").get("style")
        self.assertIn("startArrow=diamond;startFill=1;", line)
        said = {c.get("id"): c for c in root.iter("mxCell") if c.get("parent") == "own-line-1"}
        self.assertEqual({k: v.get("value") for k, v in said.items()}, {"own-line-1~start": "1",
                                                                         "own-line-1~end": "owner 0..*"})
        for cell in said.values():
            self.assertNotIn("labelBorderColor", cell.get("style"))
            self.assertIn("fontColor=%s;" % drawn.CAPTION_INK, cell.get("style"))
            self.assertEqual(cell.find("mxGeometry").get("relative"), "1")

    def test_a_loops_points_are_kept_on_the_page(self) -> None:
        from terrane.render_drawio import diagram_xml
        scene, own = self.scene([ACCOUNT, dict(LINE, to="class-1")])
        self.assertEqual(list(own["line-1"].points), self_loop((0.0, 0.0, 220.0, 98.0)))
        root = ET.fromstring(diagram_xml(scene))
        edge = [o for o in root.iter("UserObject") if o.get("id") == "own-line-1"][0]
        self.assertEqual(len(edge.findall("mxCell/mxGeometry/Array/mxPoint")), 3)

    def test_icon_tiles_draw_a_class_as_illustrated_does(self) -> None:
        from terrane.render_drawio import diagram_xml
        plain = {"key": "n", "role": "shape", "label": "Plain", "at": [300, 0], "size": [100, 50]}
        flat, _ = self.scene([ACCOUNT, plain])
        tiled, own = self.scene([ACCOUNT, plain], "tiles")
        self.assertEqual(ET.tostring(self.group(tiled, "class-1")), ET.tostring(self.group(flat, "class-1")))
        for page in (diagram_xml(flat), diagram_xml(tiled)):
            self.assertIn("swimlane;", page)
        cells = [o for o in ET.fromstring(diagram_xml(tiled)).iter("UserObject") if o.get("id") == "own-class-1"]
        self.assertIn("swimlane;", cells[0].find("mxCell").get("style"))
        self.assertNotIn("gradientColor", cells[0].find("mxCell").get("style"))
        self.assertEqual(own["n"].look, "tiles")


#: The class diagram the brief names, as Mermaid writes it.
MERMAID = """classDiagram
class Account {
  <<abstract>>
  -UUID accountId
  +openedOn: Date
  +close(reason: Text) void
}
class Owner
<<interface>> Owner
Account <|-- Savings
Owner <|.. Savings
Account "1" *-- "0..*" Transaction : holds
"""
#: The rest of what is read: each arrow either way round, members in either
#: order, static and abstract, an enumeration, a member said outside braces,
#: a comment and a direction.
MERMAID_MORE = """classDiagram
direction LR
%% the shapes
class Shape {
  <<Interface>>
  +area()* double
  #draw(on: Canvas): void
  ~reset()$
  +int count$
}
class State {
  <<enumeration>>
  OPEN
  SHUT
}
Account : +int balance
Account : -List<Order> orders
Customer "1" --> "0..*" Order : places
Order -- Invoice
Order ..> Clock
Clock <.. Invoice
Circle ..|> Shape
Wheel "4" --* "1" Car
Driver --o Car
Car o-- Seat
Car --> Car
Square --|> Rectangle
"""


class TestFromText(unittest.TestCase):
    """From text reads Mermaid's class diagram: `readMermaid` in
    `canvas/uml.js`, run whole in a page, gives classes and relationships
    the file can hold, each the right way round; a line it cannot read is
    named and nothing is drawn. Text the other readers take still goes to
    them."""

    WEB = Path(__file__).resolve().parents[2] / "80_APP" / "web" / "canvas"

    def run_js(self, body: str, before: str = "") -> object:
        import json

        from terrane.draw.browser import Chrome, browser_path

        if not browser_path():
            self.skipTest("no browser on this machine")
        source = (self.WEB / "uml.js").read_text(encoding="utf-8")
        with Chrome() as chrome:
            page = chrome.page("about:blank")
            return json.loads(page.evaluate("(function () {\n%s\nvar U = window.TerraneUml;\n%s\n%s\n})()"
                                            % (source, before, body)))

    def read(self, *texts: str) -> list:
        """What readMermaid makes of each text; and each, drawn as From
        text draws it, a file the reader takes (`loads`)."""
        import json

        got = self.run_js("return JSON.stringify(%s.map(U.readMermaid));" % json.dumps(list(texts)))
        self.loads(*texts)
        return got

    #: The page drawClasses needs, and no more: an engine that keeps what is
    #: added, and an ELK that lays the classes in rows and starts each line
    #: at its source's foot and ends it at its target's head, so from_at and
    #: to_at are set as the real layout sets them.
    DRAW_PAGE = """
var made = [];
function bag() { return Object.create(null); }
function textOrigin() { return {x: 40, y: 40}; }
var eng = {origin: function () { return {x: 0, y: 0}; }, naturalWidth: function (c) { return U.naturalWidth(c, function (t, s) { return String(t).length * s * 0.6; }); },
  add: function (spec) { var k = (spec.role === 'line' ? 'line-' : 'class-') + (made.length + 1);
    made.push(Object.assign({key: k}, JSON.parse(JSON.stringify(spec)))); return k; }};
window.ELK = function () {};
window.ELK.prototype.layout = function (g) {
  var at = {};
  g.children.forEach(function (c, i) { c.x = (i % 3) * 320; c.y = Math.floor(i / 3) * 260; at[c.id] = c; });
  g.edges.forEach(function (e) {
    var s = at[e.sources[0]], t = at[e.targets[0]];
    // Words ELK put at the very start of a line, or past its end.
    (e.labels || []).forEach(function (l) { l.x = s.x + s.width * 0.25 - l.width / 2; l.y = s.y + s.height - l.height / 2; });
    e.sections = [{startPoint: {x: s.x + s.width * 0.25, y: s.y + s.height}, endPoint: {x: t.x + t.width * 0.75, y: t.y}}];
  });
  return Promise.resolve(g);
};
"""

    def drawn(self, *texts: str) -> list:
        """Each text through canvas.js's drawClasses, as From text draws it:
        {error} where it is refused, else {items}, the file's items with
        their places, sizes and line ends."""
        import json

        from terrane.draw.browser import Chrome, browser_path

        if not browser_path():
            self.skipTest("no browser on this machine")
        canvas = (self.WEB / "canvas.js").read_text(encoding="utf-8")
        draw = canvas[canvas.index("  function drawClasses("):canvas.index("  /* A sequence from text")] \
            + canvas[canvas.index("  //: A step aside this small"):canvas.index("  /* Where everything goes, by ELK's layered")]
        source = (self.WEB / "uml.js").read_text(encoding="utf-8")
        script = ("(function () {\n%s\nvar U = window.TerraneUml;\n%s\n%s\nvar texts = %s;\n"
                  "return texts.reduce(function (p, t) { return p.then(function (all) {\n"
                  "  made = [];\n"
                  "  return Promise.resolve(drawClasses(t, eng)).then(function (r) {\n"
                  "    if (r.error) all.push({error: r.error}); else { r.draw(); all.push({items: made}); }\n"
                  "    return all; }); }); }, Promise.resolve([])).then(JSON.stringify);\n})()"
                  % (source, self.DRAW_PAGE, draw, json.dumps(list(texts))))
        with Chrome() as chrome:
            page = chrome.page("about:blank")
            got = json.loads(page.evaluate(script, await_promise=True))
        out = []
        for one in got:
            if "error" in one:
                out.append(one)
                continue
            items = []
            for spec in one["items"]:
                item = {k: v for k, v in spec.items() if k != "box"}
                if "box" in spec:
                    box = spec["box"]
                    item["at"], item["size"] = [box["x"], box["y"]], [box["w"], box["h"]]
                items.append(item)
            out.append({"items": items})
        return out

    def loads(self, *texts: str) -> None:
        """Each text drawn loads in the file's reader as it was drawn, each
        class the height its rows give it."""
        for text, one in zip(texts, self.drawn(*texts)):
            if "error" in one:
                continue
            with self.subTest(text=text[:60]):
                items = one["items"]
                try:
                    got = read(items, "here")
                except AnnotationError as exc:  # the file the canvas would save, refused
                    self.fail("%s\n%s" % (exc, items))
                self.assertEqual(got, items)
                for item in items:
                    if item["role"] == "shape":
                        self.assertEqual(class_height(item), item["size"][1])

    def test_the_brief_s_diagram_is_read_the_right_way_round(self) -> None:
        got = self.read(MERMAID)[0]
        self.assertEqual(got["error"], "")
        cls = {"role": "shape", "shape": "class"}
        self.assertEqual(got["classes"], [
            dict(cls, label="Account", kind="abstract",
                 attributes=[{"name": "accountId", "type": "UUID", "visibility": "private"},
                             {"name": "openedOn", "type": "Date"}],
                 operations=[{"name": "close", "params": "reason: Text", "type": "void"}]),
            dict(cls, label="Owner", kind="interface"),
            dict(cls, label="Savings"),
            dict(cls, label="Transaction")])
        line = {"role": "line", "route": "square"}
        self.assertEqual(got["relations"], [
            dict(line, **{"from": "Savings", "to": "Account", "relation": "inheritance"}),
            dict(line, **{"from": "Savings", "to": "Owner", "relation": "realization"}),
            dict(line, **{"from": "Account", "to": "Transaction", "relation": "composition",
                          "multiplicity": {"start": "1", "end": "0..*"}, "label": "holds"})])

    def test_every_arrow_and_form_of_member(self) -> None:
        got = self.read(MERMAID_MORE)[0]
        self.assertEqual(got["error"], "")
        classes = {c["label"]: c for c in got["classes"]}
        self.assertEqual(list(classes), ["Shape", "State", "Account", "Customer", "Order", "Invoice", "Clock", "Circle",
                                         "Wheel", "Car", "Driver", "Seat", "Square", "Rectangle"])
        self.assertEqual(classes["Shape"]["kind"], "interface")
        self.assertEqual(classes["Shape"]["operations"], [
            {"name": "area", "type": "double", "abstract": True},
            {"name": "draw", "params": "on: Canvas", "type": "void", "visibility": "protected"},
            {"name": "reset", "visibility": "package", "static": True}])
        self.assertEqual(classes["Shape"]["attributes"], [{"name": "count", "type": "int", "static": True}])
        self.assertEqual(classes["State"], {"role": "shape", "shape": "class", "label": "State", "kind": "enum",
                                            "values": ["OPEN", "SHUT"]})
        self.assertEqual(classes["Account"]["attributes"], [
            {"name": "balance", "type": "int"}, {"name": "orders", "type": "List<Order>", "visibility": "private"}])
        ends = [[r["from"], r["to"], r["relation"], r.get("navigable"), r.get("multiplicity"), r.get("label")]
                for r in got["relations"]]
        self.assertEqual(ends, [
            ["Customer", "Order", "association", True, {"start": "1", "end": "0..*"}, "places"],
            ["Order", "Invoice", "association", None, None, None],
            ["Order", "Clock", "dependency", None, None, None],
            ["Invoice", "Clock", "dependency", None, None, None],
            ["Circle", "Shape", "realization", None, None, None],
            ["Car", "Wheel", "composition", None, {"start": "1", "end": "4"}, None],
            ["Car", "Driver", "aggregation", None, None, None],
            ["Car", "Seat", "aggregation", None, None, None],
            ["Car", "Car", "association", True, None, None],
            ["Square", "Rectangle", "inheritance", None, None, None]])

    def test_what_it_makes_loads_in_the_file(self) -> None:
        import json

        got = self.run_js("return JSON.stringify([%s, %s].map(function (t) {\n"
                          "  var r = U.readMermaid(t);\n"
                          "  return {read: r, heights: r.classes.map(U.classHeight)}; }));"
                          % (json.dumps(MERMAID), json.dumps(MERMAID_MORE)))
        for made in got:
            read_ = made["read"]
            keys = {c["label"]: "class-%d" % i for i, c in enumerate(read_["classes"], 1)}
            items = [dict(c, key=keys[c["label"]], at=[i * 300, 0], size=[200, h])
                     for i, (c, h) in enumerate(zip(read_["classes"], made["heights"]))]
            items += [dict(r, key="line-%d" % i, **{"from": keys[r["from"]], "to": keys[r["to"]]})
                      for i, r in enumerate(read_["relations"], 1)]
            self.assertEqual(read(items, "here"), items)
            for item in items:
                if item["role"] == "shape":
                    self.assertEqual(class_height(item), item["size"][1])

    def test_a_line_it_cannot_read_is_named_and_nothing_is_drawn(self) -> None:
        unreadable = "This line cannot be read as a class diagram: \u201c%s\u201d"
        cases = [
            ("classDiagram\nnamespace Bank {\nclass Account\n}", unreadable % "namespace Bank {"),
            ("classDiagram\nclass List~T~", unreadable % "class List~T~"),
            ("class Box {\n  +List~T~ items\n}", unreadable % "+List~T~ items"),
            ("class Account {\n  one two three\n}", unreadable % "one two three"),
            ("class Account {\n  +int count*\n}", unreadable % "+int count*"),
            ("class Account {\n  <<service>>\n}", unreadable % "<<service>>"),
            # Neither is a member: each was read as an attribute.
            ("class Account {\n  <<interface>> Owner\n}", unreadable % "<<interface>> Owner"),
            ("class Account {\n  direction LR\n}", unreadable % "direction LR"),
            ("classDiagram\nA .. B", unreadable % "A .. B"),
            ("classDiagram\nA <|--|> B", unreadable % "A <|--|> B"),
            ("classDiagram\nclass Account {\n  -UUID accountId", "The class Account is opened with { and never closed."),
            ("class Owner\n<<interface>> Owner\nOwner <|-- Savings",
             "\u201cOwner <|-- Savings\u201d cannot be drawn: a class realizes an interface; "
             "inheritance joins two classes or two interfaces."),
            ("class Clock\nClock ..|> Clock", "\u201cClock ..|> Clock\u201d cannot be drawn: a realization ends at an interface."),
            ('classDiagram\nA "1" <|-- "2" B', '\u201cA "1" <|-- "2" B\u201d cannot be drawn: only an association, an '
             "aggregation or a composition has a multiplicity."),
            ("classDiagram\n%% nothing yet", "Nothing to draw yet: name a class, as class Account, or join two, "
             "as Account <|-- Savings."),
        ]
        got = self.read(*[c[0] for c in cases])
        for (text, error), said in zip(cases, got):
            with self.subTest(text=text):
                self.assertEqual(said, {"classes": [], "relations": [], "error": error})

    def test_either_of_mermaids_first_lines_is_taken(self) -> None:
        # `classDiagram-v2` is written as often, and was refused as a line.
        plain, v2 = self.read("classDiagram\nclass Account\nAccount <|-- Savings",
                              "classDiagram-v2\nclass Account\nAccount <|-- Savings")
        self.assertEqual(v2["error"], "")
        self.assertEqual(v2, plain)
        said = self.run_js("return JSON.stringify(['classDiagram-v2\\nA --> B', 'classDiagram-v3\\nA --> B', 'A --> B']"
                           ".map(function (t) { return U.isClassText(t, false); }));")
        self.assertEqual(said, [True, False, False])

    def test_a_multiplicity_is_trimmed_a_blank_one_dropped_and_a_long_one_refused(self) -> None:
        # A quoted multiplicity of spaces alone, or over the reader's 120,
        # went into the file, and every save after it was refused.
        longest, over = "1" * 120, "1" * 121
        texts = ['classDiagram\nA " " --> "1" B', 'classDiagram\nA "  0..1 " -- B', 'classDiagram\nA " " *-- "  " B',
                 'classDiagram\nA " " <|-- B', 'classDiagram\nA "%s" -- B' % longest, 'classDiagram\nA "%s" -- B' % over,
                 'classDiagram\nA -- "%s" B' % over]
        got = self.read(*texts)
        mult = [[r.get("multiplicity") for r in g["relations"]] for g in got[:5]]
        self.assertEqual(mult, [[{"end": "1"}], [{"start": "0..1"}], [None], [None], [{"start": longest}]])
        self.assertEqual([g["error"] for g in got[:5]], [""] * 5)
        for text, said in zip(texts[5:], got[5:]):
            with self.subTest(text=text[:30]):
                self.assertEqual(said, {"classes": [], "relations": [], "error":
                                        "“%s” cannot be drawn: a multiplicity is up to 120 characters."
                                        % text.split("\n")[1]})

    def test_names_every_object_has_are_classes_like_any_other(self) -> None:
        # `class constructor` was dropped, `A --> toString` threw in
        # drawClasses, and `constructor : int x` threw in readMermaid: the
        # names were looked up in maps that already held them.
        names = ["constructor", "toString", "__proto__", "hasOwnProperty", "valueOf"]
        texts = []
        for name in names:
            texts += ["classDiagram\nclass %s" % name, "classDiagram\n%s : int x" % name,
                      "classDiagram\nAccount --> %s" % name, "classDiagram\n%s <|-- Savings\n%s : +close() void" % (name, name)]
        got = self.read(*texts)
        for text, said in zip(texts, got):
            with self.subTest(text=text):
                self.assertEqual(said["error"], "")
        cls = {"role": "shape", "shape": "class"}
        for i, name in enumerate(names):
            self.assertEqual(got[4 * i]["classes"], [dict(cls, label=name)])
            self.assertEqual(got[4 * i + 1]["classes"], [dict(cls, label=name, attributes=[{"name": "x", "type": "int"}])])
            self.assertEqual([c["label"] for c in got[4 * i + 2]["classes"]], ["Account", name])
            self.assertEqual([(r["from"], r["to"]) for r in got[4 * i + 2]["relations"]], [("Account", name)])
            self.assertEqual([(r["from"], r["to"]) for r in got[4 * i + 3]["relations"]], [("Savings", name)])
        # A kind of Mermaid's is looked up as its own too.
        self.assertEqual(self.read("class A {\n  <<constructor>>\n}")[0]["error"],
                         "This line cannot be read as a class diagram: “<<constructor>>”")

    def test_text_the_other_readers_take_still_goes_to_them(self) -> None:
        # Which reader: textKind run in the page over each kind's sample, on
        # a diagram of no kind and on one of its own, as it was before class
        # diagrams were read; and Mermaid's class text by its own marks.
        import json

        canvas = (self.WEB / "canvas.js").read_text(encoding="utf-8")
        source = canvas[canvas.index("  var CONNECTORS = "):canvas.index("  function openFromText(")] \
            + canvas[canvas.index("  function textKind("):canvas.index("  // Drawn as one step of Undo")]
        sample = canvas[canvas.index("  var TEXT_SAMPLE = "):canvas.index("  var CONNECTORS = ")]
        cloud = "API [icon: aws-api-gateway]\nVPC {\n  Server [icon: aws-ec2]\n  Data [icon: aws-rds]\n}\nAPI > Server > Data"
        er = ("users [icon: user, color: blue] {\n  id string pk\n  displayName string\n  teams string\n}\n\n"
              "teams [icon: users] {\n  id string pk\n  name string\n}\n\nusers.teams <> teams.id")
        entities = "customer {\n  id uuid\n  name text\n}\naccount {\n  id uuid\n  customer_id uuid\n}"
        sequence = ("autoNumber on\n\nClient [icon: monitor]\nServer [icon: server]\n\nClient > Server: Data request\n"
                    "activate Server\nloop [label: until success] {\n  Server > Server: Check\n}\n"
                    "Server --> Client: Data response\ndeactivate Server")
        process = ("Customer {\n  Need product [type: event]\n  Place order [type: activity]\n}\n"
                   "Need product > Place order\nPlace order --> Verify payment : Order")
        flow = "Start [shape: oval]\nValid? [shape: diamond]\nStart > Valid?\nValid? > End: Yes"
        texts = {"sample": ("cloud", None), "cloud": ("cloud", cloud), "er": ("er", er), "entities": ("er", entities),
                 "sequence": ("sequence", sequence), "process": ("process", process), "flow": ("flow", flow)}
        got = self.run_js(
            "var texts = %s, out = {};\n"
            "Object.keys(texts).forEach(function (name) {\n"
            "  var t = texts[name][1] === null ? TEXT_SAMPLE : texts[name][1];\n"
            "  out[name] = ['', texts[name][0], 'uml'].map(function (k) { said = k; return textKind(t); });\n"
            "});\n"
            "out.mermaid = [%s, 'class Owner', 'class Owner {', 'Account <|-- Savings', 'Account --> Savings: holds']\n"
            "  .map(function (t) { return ['', 'uml'].map(function (k) { said = k; return textKind(t); }); });\n"
            "return JSON.stringify(out);" % (json.dumps(texts), json.dumps(MERMAID)),
            before="var cv = {data: {}}, said = '';\nfunction diagramKind() { return said; }\n" + source + sample)
        # On no kind and on its own, what it got before.
        before = {"sample": "", "cloud": "", "er": "er", "entities": "er", "sequence": "sequence", "process": "process",
                  "flow": ""}
        for name, kind in before.items():
            with self.subTest(text=name):
                self.assertEqual(got[name][:2], [kind, kind])
        # On a UML diagram a sequence, a process and an entity text are still
        # theirs; boxes joined by an arrow Mermaid has are read as classes.
        # But for entities told by their columns alone: a diagram that says it
        # is of UML is not guessed to be of tables.
        self.assertEqual({n: got[n][2] for n in before}, {"sample": "uml", "cloud": "", "er": "er", "entities": "",
                                                           "sequence": "sequence", "process": "process", "flow": ""})
        self.assertEqual(got["mermaid"], [["uml", "uml"], ["uml", "uml"], ["uml", "uml"], ["", "uml"], ["", "uml"]])


class TestTheAgentKeepsThem(unittest.TestCase):
    """What an agent changes on a diagram leaves a class and a relationship
    as they were: every key of theirs, in the order the file had them."""

    def test_a_record_added_leaves_a_class_and_its_line_equal(self) -> None:
        import tempfile

        from _fixture import remove_scratch, seeded_root
        from terrane import agent_diagram
        from terrane.loader import read_data_file
        from terrane.sketch import yaml_text

        out = Path(tempfile.mkdtemp(prefix="aac-diagram-"))
        self.addCleanup(remove_scratch, out, "aac-diagram-")
        root = seeded_root()
        diagram = agent_diagram.make_diagram(root, out, "Ledgers", records=["SYS-GL"])["diagram"]
        path = out / "diagrams" / ("%s.view.yaml" % diagram)
        mine = read([ACCOUNT, OWNER, LINE], "here")
        data = read_data_file(path)
        data["annotations"] = mine
        path.write_text(yaml_text(data), encoding="utf-8")
        before = read_data_file(path)["annotations"]
        self.assertEqual(before, mine)

        def kept(what: str) -> None:
            after = {a["key"]: a for a in read_data_file(path)["annotations"]}
            for item in before:
                self.assertEqual(after[item["key"]], item, what)

        agent_diagram.change_diagram(root, out, diagram, add=["SYS-RECON"])
        kept("add")
        said = agent_diagram.change_diagram(root, out, diagram, sketch=[{"key": "qse", "label": "Quantum"}],
                                            connect=[{"from": "class-1", "to": "qse"}], title="Classes")
        kept("sketch and connect")
        agent_diagram.change_diagram(root, out, diagram, remove=["SYS-RECON"], remove_sketch=["qse"])
        kept("remove")
        # A sketch box promoted and settled into a record: the lines moved onto the record are the
        # sketch's own, and the class and its relationship are as they were.
        agent_diagram.change_diagram(root, out, diagram, sketch=[{"key": "sk-9", "label": "Reconciler"}],
                                     connect=[{"from": "class-1", "to": "sk-9"}])
        agent_diagram._keep_promoted(out, diagram, {"sk-9": {"type": "systems", "id": "SYS-RECON", "lines": {}}})
        agent_diagram.read_diagram(root, out, diagram)
        kept("settled")
        self.assertIn("SYS-RECON", read_data_file(path)["scope"]["pin"])
        self.assertTrue(said["lines"])

    def test_a_class_is_not_promoted_and_nothing_is_written(self) -> None:
        # Promoted, a class's lines were settled onto the record's id, and
        # a relationship ending at a record does not load.
        import tempfile

        from _fixture import remove_scratch, seeded_root
        from terrane import agent_diagram
        from terrane.agent import AgentError
        from terrane.loader import read_data_file
        from terrane.sketch import yaml_text

        out = Path(tempfile.mkdtemp(prefix="aac-diagram-"))
        self.addCleanup(remove_scratch, out, "aac-diagram-")
        root = seeded_root()
        diagram = agent_diagram.make_diagram(root, out, "Ledgers", records=["SYS-GL"])["diagram"]
        path = out / "diagrams" / ("%s.view.yaml" % diagram)
        data = read_data_file(path)
        data["annotations"] = read([ACCOUNT, OWNER, LINE], "here")
        path.write_text(yaml_text(data), encoding="utf-8")

        def files() -> dict:
            return {p.relative_to(out).as_posix(): p.read_bytes() for p in sorted(out.rglob("*")) if p.is_file()}

        before = files()
        with self.assertRaises(AgentError) as caught:
            agent_diagram.promote_sketch(root, out, diagram, "class-1", owner="ORG-FRAUD")
        self.assertIn("class-1 is a class", str(caught.exception))
        self.assertEqual(files(), before)


class TestTheTwoSidesAgree(unittest.TestCase):
    """What the canvas keeps a copy of, read from its sources and held
    equal to what this module says."""

    WEB = Path(__file__).resolve().parents[2] / "80_APP" / "web" / "canvas"

    def source(self, name: str) -> str:
        return (self.WEB / name).read_text(encoding="utf-8")

    @staticmethod
    def words(source: str, name: str) -> list:
        start = source.index("var %s = [" % name)
        return re.findall(r'"(\w+)"', source[start:source.index("]", start)])

    def test_a_classs_paints_are_its_looks(self) -> None:
        self.assertEqual(tuple(self.words(self.source("canvas.js"), "CLASS_PAINTS")), uml.CLASS_LOOKS)

    def test_the_keys_of_a_class_and_a_relationship(self) -> None:
        engine = self.source("engine.js")
        self.assertEqual(set(self.words(engine, "CLASS_KEYS")), CLASS_KEYS)
        self.assertEqual(set(self.words(engine, "RELATION_KEYS")), RELATION_KEYS)
        self.assertEqual(set(self.words(self.source("uml.js"), "RELATION_KEYS")), RELATION_KEYS)

    def test_the_panel_takes_as_many_words_at_an_end_as_the_file(self) -> None:
        panel = self.source("uml-panel.js")
        most = re.findall(r'text\("(role|mult):" \+ place, [^,]+, [^,]+, (\d+),', panel)
        self.assertEqual(sorted(k for k, _ in most), ["mult", "role"])
        self.assertEqual({int(n) for _, n in most}, {uml._MOST_WORDS})

    def test_the_chapters_example_is_the_file_as_the_reader_keeps_it(self) -> None:
        # The chapter said a class's height was not written; the file has
        # `size: [w, h]`, and its rows win over the h written.
        from terrane.loader import parse_data_text

        chapter = (Path(__file__).resolve().parents[2] / "00_METHOD" / "AAC-17_DRAWING_FROM_PYTHON.md").read_text(
            encoding="utf-8")
        start = chapter.index("```yaml\ndrawing: uml\n") + len("```yaml\n")
        example = parse_data_text(chapter[start:chapter.index("```", start)])
        self.assertEqual(read(example["annotations"], "here"), example["annotations"])
        self.assertNotIn("so it is not written", chapter)


class TestAClassIsNotTurned(unittest.TestCase):
    """A class turned by its handle, or with a group, was saved with
    `rotate`, which the reader refuses: every save after it failed. The
    canvas asks one question, `turns`, wherever it turns a box or writes
    one turned."""

    WEB = Path(__file__).resolve().parents[2] / "80_APP" / "web" / "canvas"

    def setUp(self) -> None:
        self.engine = (self.WEB / "engine.js").read_text(encoding="utf-8")

    def body(self, head: str) -> str:
        start = self.engine.index(head)
        return self.engine[start:self.engine.index("\n  }\n", start)]

    def test_turns_is_asked_by_the_handle_the_group_and_the_file(self) -> None:
        self.assertIn("turns(cell.terraneOwn)", self.body("    graph.isCellRotatable = function (cell) {"))
        self.assertIn("if (turns(b.c.terraneOwn)) {", self.body("  function turnTogether(keys, degrees) {"))
        self.assertIn("if (turn && turns(a)) { a.rotate = turn; item.rotate = turn; } else delete a.rotate;",
                      self.body("  function serialize() {"))
        update = self.body("  function update(key, patch) {")
        self.assertIn("if (patch.rotate !== undefined && turns(a))", update)

    def test_a_class_does_not_turn_and_the_rest_turn_as_before(self) -> None:
        import json

        from terrane.draw.browser import Chrome, browser_path

        if not browser_path():
            self.skipTest("no browser on this machine")
        source = "".join(self.engine[self.engine.index(h):self.engine.index("\n", self.engine.index(h))] + "\n"
                         for h in ("  var TURNS = ", "  function isClass(item) ")) + self.body("  function turns(") + "\n  }\n"
        items = [{"role": "shape", "shape": "class"}, {"role": "shape", "shape": "rectangle"}, {"role": "shape"},
                 {"role": "note"}, {"role": "text"}, {"role": "frame"}, {"role": "pool"}, {"role": "lane"},
                 {"role": "shape", "shape": "entity"}]
        with Chrome() as chrome:
            page = chrome.page("about:blank")
            got = json.loads(page.evaluate("(function () {\n%s\nreturn JSON.stringify(%s.map(turns)); })()"
                                           % (source, json.dumps(items))))
        self.assertEqual(got, [False, True, True, True, True, False, False, False, True])


if __name__ == "__main__":
    unittest.main()
