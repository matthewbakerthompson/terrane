"""Nothing an estate says becomes markup in what the engine writes.

A palette's ink closed the attribute it was written into and brought a
`script`, a `foreignObject` with a handler and an image from another site
into the picture, which then parsed as good SVG. A stray quote or a control
character in a name did less harm and no good: the file would not open. So
each case is held twice: through the door a person draws by, where the
palette's own check stops a bad color, and at the painters with that check
gone, where the escaping has to.
"""

from __future__ import annotations

import copy
import html
import importlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import terrane  # noqa: E402
from terrane import markup, palette as palette_module, validate  # noqa: E402
from terrane.blocks import load_components  # noqa: E402
from terrane.draw import render_sequence_svg, render_svg  # noqa: E402
from terrane.css_colors import NAMED_COLORS  # noqa: E402
from terrane.icons import IconMap, web_dir  # noqa: E402
from terrane.palette import BASES, INK, Palette, Swatch, color, palette_problems  # noqa: E402
from terrane.payload import graph_payload  # noqa: E402
from terrane.render_sequence import all_flows  # noqa: E402

from _fixture import REPO, drawable, remove_scratch, seeded_model, seeded_root, seeded_views  # noqa: E402

EVIL = ('#111">x</text><script>alert(1)</script><foreignObject onload="x()"/>'
        '<image href="https://evil.example/x"/><text fill="#111')
#: A quote, a tag, and characters XML 1.0 has no way to write.
NAME = 'A\x01B\x0b "<script>alert(1)</script>" & \ufffeC'


def sketch(palette=None, name="Ledger", **more) -> dict:
    return dict({
        "model": {"name": "Estate", "palette": palette or {}},
        "actors": [{"actor_id": "ACT-ONE", "name": name}],
        "systems": [{"system_id": "SYS-A", "name": name}, {"system_id": "SYS-B", "name": "B"}],
        "interfaces": [{"interface_id": "IF-A-B", "name": name, "protocol": name,
                        "source_system_id": "SYS-A", "target_system_id": "SYS-B"}],
        "flows": [{"flow_id": "FLOW-ONE", "name": name, "trigger": name, "target_latency": name}],
        "relations": {"flow_step": [{"flow_id": "FLOW-ONE", "interface_id": "IF-A-B", "sequence": 1}],
                      "actor_uses_system": [{"actor_id": "ACT-ONE", "system_id": "SYS-A"}]},
        "views": ["application-landscape", "integration-architecture", {
            "view_id": "own", "title": name, "description": name, "kind": "diagram", "layout": "LR",
            "node_label": "name", "scope": {"include": [{"type": "systems"}]}, "edges": [{"via": "interfaces"}],
            "style": {"color_by": "type"}}],
    }, **more)


class Inert(unittest.TestCase):
    def assertInert(self, svg: str) -> ET.Element:
        root = ET.fromstring(svg.encode("utf-8"))
        for element in root.iter():
            tag = element.tag.rpartition("}")[2]
            self.assertNotIn(tag, ("script", "foreignObject", "iframe", "object", "embed", "use"))
            for key, value in element.attrib.items():
                name = key.rpartition("}")[2]
                self.assertFalse(name.lower().startswith("on"), "%s=%r on %s" % (name, value, tag))
                if name == "href":
                    # The engine writes one kind: a mark's own file, inside the picture.
                    self.assertTrue(value.startswith("data:image/"), value[:80])
        return root


class TestThroughTheDoor(Inert):
    def test_a_palette_color_brings_no_markup_into_any_picture(self) -> None:
        for part in ("fill", "stroke", "ink"):
            swatch = dict({"fill": "#ffffff", "stroke": "#000000"}, **{part: EVIL})
            drawn = terrane.diagrams(sketch({"systems": swatch, "actors": swatch}))
            self.assertGreaterEqual(len(drawn), 4, drawn.notes)
            for name, drawing in drawn.items():
                with self.subTest(part=part, picture=name):
                    self.assertInert(drawing.svg)
                    self.assertNotIn("evil.example", drawing.svg)
            self.assertTrue(any("palette.color" in n for n in drawn.notes), drawn.notes)

    def test_a_stray_quote_in_a_color_still_draws(self) -> None:
        for name, drawing in terrane.diagrams(sketch({"systems": {"fill": '#ff"f', "stroke": "#000"}})).items():
            with self.subTest(picture=name):
                self.assertInert(drawing.svg)

    def test_names_with_quotes_tags_and_control_characters_are_words(self) -> None:
        for name, drawing in terrane.diagrams(sketch(name=NAME)).items():
            with self.subTest(picture=name):
                root = self.assertInert(drawing.svg)
                self.assertIn("<script>", "".join(root.itertext()))


class TestThePainters(Inert):
    """The palette's check taken away, by writing the payload by hand: what
    a color holds still cannot close the attribute it is in."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.model = seeded_model()
        root = seeded_root()
        cls.icons = IconMap(web_dir(root))
        cls.components = load_components(root)
        cls.views = {v.view_id: v for v in seeded_views()}

    def _evil(self, value, key=""):
        if isinstance(value, dict):
            return {k: self._evil(v, k) for k, v in value.items()}
        if isinstance(value, list):
            return [self._evil(v, key) for v in value]
        return EVIL if key in ("fill", "stroke", "ink", "bfill", "bstroke", "bink") else value

    def test_every_layout_and_its_legend(self) -> None:
        for view_id in ("application-landscape", "network-topology", "capability-map", "system-context"):
            view = drawable(self.model, self.views[view_id])
            payload = graph_payload(self.model, view, Palette(), self.icons, self.components)
            with self.subTest(view=view_id):
                svg = render_svg(self._evil(copy.deepcopy(payload)), icon_loader=self.icons.read)
                self.assertInert(svg)
                self.assertIn("evil.example", svg)  # it did reach the painter, as words

    def test_a_line_with_an_ink_of_its_own(self) -> None:
        view = drawable(self.model, self.views["network-topology"])
        payload = copy.deepcopy(graph_payload(self.model, view, Palette(), self.icons, self.components))
        for element in payload["elements"]:
            if element["data"].get("source"):
                element["data"]["stroke"] = EVIL
        self.assertInert(render_svg(payload, icon_loader=self.icons.read))

    def test_a_sequence(self) -> None:
        palette = Palette()
        palette.types.update({"systems": Swatch(EVIL, EVIL, EVIL), "actors": Swatch(EVIL, EVIL, EVIL)})
        self.assertInert(render_sequence_svg(self.model, all_flows(self.model)[0], palette))

    def test_a_link_that_was_never_checked_is_not_a_link(self) -> None:
        from terrane.draw.annotations import _linked

        for link in ("javascript:alert(1)", 'https://x" onclick="y', "data:text/html,x"):
            self.assertEqual(_linked("<g/>", {"link": link}), "<g/>", link)
        self.assertIn('href="https://example.com/a"', _linked("<g/>", {"link": "https://example.com/a"}))


class TestTheEscaping(unittest.TestCase):
    def test_what_xml_cannot_hold_is_left_out_and_the_rest_is_kept(self) -> None:
        bad = "".join(map(chr, list(range(9)) + [11, 12] + list(range(14, 32)) + [0xFFFE, 0xFFFF, 0xD800, 0xDFFF]))
        kept = "a\tb\nc é \u2028 \U0001f600 \ufffd"
        for write in (markup.escape, markup.attr, lambda t: markup.quoteattr(t)[1:-1]):
            self.assertEqual(write(bad), "")
            ET.fromstring("<a>%s</a>" % write(kept + bad))
        self.assertEqual(markup.escape(kept), kept)
        self.assertEqual(markup.attr("a\"b'<&>"), "a&quot;b'&lt;&amp;&gt;")

    def test_no_writer_takes_the_standard_library_s_own(self) -> None:
        """`saxutils.escape` keeps a control character, and a writer that
        imports it is one more file that will not open."""
        for path in sorted((REPO / "50_ENGINE" / "terrane").rglob("*.py")):
            if path.name != "markup.py":
                self.assertNotIn("saxutils", path.read_text(encoding="utf-8"), path.name)


class TestThePalettesColors(unittest.TestCase):
    def test_a_color_is_written_with_six_digits_however_it_was_given(self) -> None:
        for given, want in (("#fff7ed", "#fff7ed"), ("#FFF7ED", "#FFF7ED"), ("#abc", "#aabbcc"),
                            ("#000f", "#000000"), ("#00000000", "#ffffff"), ("#00000080", "#7f7f7f")):
            self.assertEqual(color(given), want, given)

    def test_anything_else_is_no_color(self) -> None:
        for given in ("transparent", "inherit", "currentColor", "none", "reddish", "navy ", "rgb(1,2,3)", "url(https://evil.example/#a)", "#ff", "#fffff", "#ggg", "fff", "", None,
                      123456, ["#fff"], "#fff\n", " #fff", EVIL):
            self.assertIsNone(color(given), repr(given))

    def test_a_css_name_is_its_six_digits(self) -> None:
        self.assertEqual(len(NAMED_COLORS), 148)
        for name, want in (("white", "#ffffff"), ("navy", "#000080"), ("NAVY", "#000080"), ("DarkSlateGr" "ey", "#2f4f4f"),
                           ("darkslategray", "#2f4f4f"), ("gray", "#808080"), ("gr" "ey", "#808080"),
                           ("rebeccapurple", "#663399"), ("aqua", "#00ffff"), ("cyan", "#00ffff"),
                           ("yellowgreen", "#9acd32"), ("aliceblue", "#f0f8ff")):
            self.assertEqual(color(name), want, name)
        for name, value in NAMED_COLORS.items():
            self.assertRegex(name + value, "^[a-z]+#[0-9a-f]{6}$")

    def test_names_draw_in_those_colors_however_a_view_is_colored(self) -> None:
        """They always drew, but in a view with a shaded scale, which mixes
        its tints from digits and failed on a name."""
        named = Palette({"systems": {"fill": "white", "stroke": "navy", "ink": "DimGray"}})
        for dimension, value in (("type", "systems"), ("status", "Active"), ("criticality", "High"), (None, "")):
            style = named.node_style("systems", dimension, value)
            self.assertEqual((style.stroke, style.ink), ("#000080", "#696969"), dimension)
            if dimension != "criticality":
                self.assertEqual(style.fill, "#ffffff", dimension)
        self.assertRegex(named.node_style("systems", "criticality", "High").fill, "^#[0-9a-f]{6}$")

    def test_every_shipped_color_is_one(self) -> None:
        for name, base in BASES.items():
            for swatch in list(base.ramp) + list(base.named.values()) + list(base.types.values()):
                for value in swatch:
                    self.assertEqual(color(value), value, name)

    def test_a_bad_part_is_drawn_in_that_keys_own_default(self) -> None:
        plain = Palette()
        given = Palette({"systems": {"fill": "#abc", "stroke": "reddish", "ink": EVIL},
                         "Vendor": {"fill": "nope", "stroke": "#123456"}})
        self.assertEqual(given.type_swatch("systems"), Swatch("#aabbcc", plain.type_swatch("systems").stroke, INK))
        self.assertEqual(given.swatch("Vendor"), Swatch(plain.swatch("Vendor").fill, "#123456", INK))

    def test_a_short_color_can_be_shaded(self) -> None:
        # `#fff` was read as six digits when a map stepped its tint, and the drawing failed.
        Palette({"systems": {"fill": "#fff", "stroke": "#000"}}).node_style("systems", "criticality", "High")

    def test_the_problem_names_the_key_and_says_what_a_color_is(self) -> None:
        said = palette_problems({"base": "stone", "systems": {"fill": "rgb(1,2,3)", "stroke": "#000"},
                                 "stone": {"actors": {"fill": "#fff", "stroke": None}}})
        self.assertEqual(len(said), 2, said)
        self.assertIn("palette: systems: fill", said[0])
        self.assertIn("#0f766e", said[0])
        self.assertIn("a CSS color name", said[0])
        self.assertIn("palette: stone: actors: stroke", said[1])
        self.assertIn("quotes", said[1])
        for nothing in (None, {}, "x", {"base": "stone"}, {"systems": {"fill": "#fff", "stroke": "#0008"}},
                        {"systems": {"fill": "white", "stroke": "Navy"}}):
            self.assertEqual(palette_problems(nothing), [])

    def test_validate_reports_it_as_an_error(self) -> None:
        model = seeded_model()
        model.config = dict(model.config, palette={"systems": {"fill": EVIL, "stroke": "#000"}})
        found = [f for f in validate.run(model).errors if f.code == "palette.color"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].where, "10_MODEL/model.yaml")
        self.assertLess(len(found[0].message), 300)


class TestTheOtherWriters(Inert):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = Path(tempfile.mkdtemp(prefix="aac-markup-"))
        cls.drawn = terrane.diagrams(sketch(name=NAME), mermaid=True)

    @classmethod
    def tearDownClass(cls) -> None:
        remove_scratch(cls.tmp, "aac-markup-")

    def test_drawio_shows_a_name_as_typed(self) -> None:
        """draw.io reads a label as HTML, so inside the attribute the name is
        escaped once more: `<script>` in a name was a tag there."""
        path = self.tmp / "own.drawio"
        self.drawn.drawio(path)
        labels = [e.get("label") or e.get("value") or "" for e in ET.parse(path).iter()]
        named = [t for t in labels if "alert(1)" in t]
        self.assertTrue(named)
        for text in named:
            self.assertNotIn("<script", text)
            self.assertIn("<script>", html.unescape(text))

    def test_a_drawio_page_reads_back_with_its_names(self) -> None:
        from terrane.drawio_import import pages

        path = self.tmp / "plain.drawio"
        terrane.diagrams(sketch(name="Cards & <Loans>")).drawio(path)
        labels = {cell.label for _name, cells in pages(path.read_text(encoding="utf-8")) for cell in cells}
        self.assertTrue(any("Cards & <Loans>" in label for label in labels), labels)

    def test_a_named_color_is_digits_in_every_file(self) -> None:
        colors = {"fill": "white", "stroke": "navy"}
        doc = sketch({"systems": colors, "actors": colors})
        doc["views"].append({"view_id": "tinted", "title": "Tinted", "kind": "diagram", "layout": "LR", "node_label": "name",
                             "scope": {"include": [{"type": "systems"}]}, "style": {"color_by": "criticality"}})
        drawn = terrane.diagrams(doc)
        self.assertFalse([n for n in drawn.notes if "palette.color" in n])
        for name in ("own", "tinted"):
            self.assertIn('stroke="#000080"', drawn[name].svg, name)
            self.assertNotIn("navy", drawn[name].svg)
        path = self.tmp / "named.drawio"
        drawn.drawio(path)
        self.assertIn("strokeColor=#000080;", path.read_text(encoding="utf-8"))
        from terrane.draw.dml import slide_shapes

        shapes = "".join(slide_shapes(drawn["own"].scene, (0, 1, 8, 5), 2))
        self.assertIn('<a:srgbClr val="000080">', shapes)

    def test_a_library_anchor_keeps_its_quote_inside(self) -> None:
        from terrane.connections import load_connections
        from terrane import render_library

        model = seeded_model()
        kinds = load_connections(model.root)
        first = next(iter(kinds))
        page = render_library.render_connections(
            {'x"><script>': kinds[first]._replace(connection_id='x"><script>')}, model=model)
        self.assertIn('<a id="x&quot;&gt;&lt;script&gt;"></a>', page)

    def test_the_deck_is_well_formed(self) -> None:
        path = self.tmp / "deck.pptx"
        self._deck(path)
        self._parts(path)

    def _deck(self, path: Path) -> None:
        from terrane.draw.dml import slide_shapes
        from terrane.pptx import Deck

        deck = Deck(NAME)
        slide = deck.slide()
        slide.text(0, 0, 4, 1, NAME)
        slide.shapes_xml(slide_shapes(self.drawn["own"].scene, (0, 1, 8, 5), slide.next_id))
        deck.save(path)

    def _parts(self, path: Path) -> None:
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if name.endswith((".xml", ".rels")):
                    ET.fromstring(archive.read(name))

    def test_the_workbook_is_well_formed(self) -> None:
        path = self.tmp / "own.xlsx"
        self.drawn.excel(path)
        self._parts(path)

    def test_archimate_is_well_formed(self) -> None:
        from terrane.render_archimate import export_archimate

        model = seeded_model()
        first = next(iter(model.entities["systems"]))
        model.entities["systems"][first] = dict(model.entities["systems"][first], name=NAME, description=NAME)
        path = self.tmp / "archimate.xml"
        export_archimate(model, [], path)
        self.assertIn("<script>", "".join(ET.parse(path).getroot().itertext()))

    def test_a_notebook_shows_the_title_as_words(self) -> None:
        shown = self.drawn._repr_html_()
        self.assertIn("&lt;script&gt;", shown)
        self.assertNotIn("<script", shown)

    def test_the_baked_page_names_the_model_in_words(self) -> None:
        sys.path.insert(0, str(REPO / "80_APP" / "tools"))
        import export_site

        site = self.tmp / "site"
        (site / "api").mkdir(parents=True)
        (site / "api" / "overview.json").write_text(json.dumps({"modelName": "</title><script>x</script>"}),
                                                    encoding="utf-8")
        (site / "index.html").write_text("<title>Terrane</title>", encoding="utf-8")
        export_site.name_the_page(site)
        page = (site / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("<script", page)
        self.assertIn("&lt;script&gt;", page)

    def test_a_structurizr_word_stays_on_its_line(self) -> None:
        """Java ends a line at a lone carriage return too, so a name with one
        could write a line of the workspace, an `!include` among them."""
        from terrane.render_structurizr import _quote

        for end in ("\r", "\n", "\r\n", "\x0b", "\x0c", "\x85", "\u2028", "\u2029"):
            self.assertEqual(len(_quote("a%s!include https://evil.example" % end).splitlines()), 1, repr(end))
        self.assertEqual(_quote('a "b"\nc  d '), "\"a 'b' c  d\"")

    def test_a_name_on_a_gantt_stays_on_its_line(self) -> None:
        from terrane.render_mermaid import _gantt_text

        self.assertEqual(_gantt_text('Move\nclick a href "x"'), 'Move click a href "x"')

    def test_plantuml_quotes_a_connection_kinds_name(self) -> None:
        from terrane import connections

        model = seeded_model()
        kinds = connections.load_connections(model.root)
        evil = {k: v._replace(name='x")\n!include https://evil.example\n\'') for k, v in kinds.items()}
        from terrane.query import resolve
        from terrane.render_plantuml import render_plantuml

        view = next(v for v in seeded_views() if v.view_id == "integration-architecture")
        with mock.patch.object(connections, "load_connections", lambda _root: evil):
            text = render_plantuml(resolve(model, view), model)
        self.assertIn("AddRelTag(", text)
        self.assertFalse([line for line in text.splitlines() if line.startswith("!include https")])


class TestThePage(unittest.TestCase):
    """The keys of a legend and the thumbnails of the parts are markup the
    page writes itself, with the palette's colors in it."""

    def test_a_color_is_escaped_before_it_is_markup(self) -> None:
        node = shutil.which("node")
        if node is None:
            self.skipTest("node is not installed")
        app = (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")

        def function(name: str) -> str:
            found = re.search(r"^  function %s\(.*?^  }$" % name, app, re.S | re.M)
            assert found, name
            return found.group(0)

        script = "\n".join([
            "const SHAPES = {}, SHAPE_SVG = {'round-rectangle': '<rect/>'}, THUMB_W = 160, THUMB_H = 96;",
            "function el() { return {innerHTML: ''}; }",
            function("esc"), function("shapeKey"), function("boundaryKey"), function("chunkThumb"),
            "const E = JSON.parse(require('fs').readFileSync(0, 'utf8'));",
            "const node = {id: 'a', type: 'systems', name: E};",
            "console.log(JSON.stringify([shapeKey('systems', E, E, 1, 'solid'), boundaryKey({fill: E, stroke: E}),",
            "  chunkThumb({name: E, shape: {nodes: [node], edges: []}}, {systems: {fill: E, stroke: E}})]",
            "  .map(function (n) { return n.innerHTML; })));"])
        got = json.loads(subprocess.run([node, "-e", script], input=json.dumps(EVIL), capture_output=True, text=True,
                                        check=True, encoding="utf-8").stdout)
        for made in got:
            root = ET.fromstring(made)
            self.assertFalse([e.tag for e in root.iter() if e.tag in ("script", "foreignObject", "image")], made)


if __name__ == "__main__":
    unittest.main()
