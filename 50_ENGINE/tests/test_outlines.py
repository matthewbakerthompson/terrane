"""Tests for the framework outlines in `22_FRAMEWORKS/` (AAC-12).

A capability is placed in a framework by a path in the framework's terms.
Until 2026-11-24 nothing held the framework, so a path could name a service
domain BIAN does not have, and nothing could say how much of BIAN the card
issuer's map reaches. The outlines are that structure; these tests hold each
to the publisher's counts, the reading of a path to what a person would
accept, the check to what it says, and the grid's coverage to the outlines.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import validate  # noqa: E402
from terrane.matrix import matrix_of  # noqa: E402
from terrane.outlines import OUTSIDE, OutlineError, coverage, landscape, load_outlines, parse_outline  # noqa: E402
from terrane.blocks import load_components  # noqa: E402
from terrane.icons import IconMap, web_dir  # noqa: E402
from terrane.palette import Palette  # noqa: E402
from terrane.payload import graph_payload  # noqa: E402
from terrane.query import bind, resolve  # noqa: E402
from terrane.render_mermaid import render, render_table  # noqa: E402
from terrane.draw.table import render_table_svg  # noqa: E402
from terrane.draw.tiles import layout_tiles, tile_meta  # noqa: E402

from _fixture import (REPO, remove_scratch, seeded_model, seeded_root, seeded_views, setup_shared,  # noqa: E402
                      teardown_shared)


def setUpModule() -> None:
    setup_shared()


def tearDownModule() -> None:
    teardown_shared()


def _found(model, code: str) -> list:
    return [f for f in validate.run(model).findings if f.code == code]


def _depths(outline) -> dict:
    counts: dict = {}
    for node in outline.walk():
        if node.kind == "node":
            counts[node.depth] = counts.get(node.depth, 0) + 1
    return counts


class TestTheShippedOutlines(unittest.TestCase):
    """Each outline against its publisher's own counts, so a regenerated file
    that lost a branch fails here rather than in a coverage figure."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.outlines = load_outlines(REPO)

    def test_every_framework_with_a_published_structure_has_one(self) -> None:
        self.assertEqual(sorted(self.outlines), ["apqc-pcf-7-4", "bian-14", "cobit-2019", "cri-2", "dmbok-2",
                                                 "itil-4"])
        for outline in self.outlines.values():
            with self.subTest(outline=outline.outline_id):
                self.assertTrue(outline.version and outline.publisher and outline.terms and outline.url)
                self.assertIn(outline.counted, outline.levels)

    def test_bian_is_v14_whole(self) -> None:
        bian = self.outlines["bian-14"]
        depths = _depths(bian)
        self.assertEqual((depths[1], depths[2], depths[3]), (5, 38, 341))
        services = [n for n in bian.walk() if n.depth == 3]
        # Of the 258 with a published API, 257 have a description, the
        # bundle's Information Provider Operation an empty one; 242 carry
        # qualifiers or operations below, since the API files of sixteen
        # (Customer Surveys, Operations Log among them) list neither.
        self.assertEqual(sum(1 for s in services if s.description), 257)
        self.assertEqual(sum(1 for s in services if s.children), 242)
        self.assertEqual(len(bian.counted_nodes()), 341)
        # The API files' CamelCase lost the space before "and"; the outline
        # puts it back, and leaves the real words of that shape alone.
        names = {n.name for n in bian.walk()}
        self.assertIn("Product and Service Planning", names)
        self.assertNotIn("Productand Service Planning", names)
        self.assertTrue(any("Brand" in name for name in names))
        self.assertTrue(bian.checked)

    def test_cri_is_the_profile_by_identifier(self) -> None:
        cri = self.outlines["cri-2"]
        self.assertEqual(_depths(cri), {1: 7, 2: 26, 3: 110, 4: 291})
        self.assertEqual([n.name for n in cri.roots],
                         ["Govern", "Identify", "Protect", "Detect", "Respond", "Recover", "Extend"])
        # Extend's categories have no NIST name, and none is made up.
        extend = cri.roots[-1]
        self.assertEqual([(c.id, c.name) for c in extend.children],
                         [("EX.CN", ""), ("EX.DD", ""), ("EX.MM", ""), ("EX.TR", "")])
        # No statement text: below the category, identifiers alone.
        self.assertTrue(all(not n.name for n in cri.walk() if n.depth >= 3))

    def test_the_names_only_lists_are_the_publishers_counts_and_not_checked(self) -> None:
        expected = {"itil-4": (2, 34), "dmbok-2": (1, 11), "apqc-pcf-7-4": (1, 13), "cobit-2019": (2, 40)}
        for outline_id, (depth, count) in expected.items():
            with self.subTest(outline=outline_id):
                outline = self.outlines[outline_id]
                self.assertEqual(_depths(outline)[depth], count)
                self.assertFalse(outline.checked)
                self.assertFalse(any(n.description for n in outline.walk()))

    def test_apqc_is_numbered_as_7_4_numbers_it(self) -> None:
        apqc = self.outlines["apqc-pcf-7-4"]
        self.assertEqual(apqc.resolve("6.0 Manage Customer Service").id, "6.0")
        self.assertEqual(apqc.resolve("7.0 Develop and Manage Human Capital").id, "7.0")
        # The older release's number with this one's name is not this one.
        self.assertIsNone(apqc.resolve("6.0 Develop and Manage Human Capital"))

    def test_the_title_says_the_release_once(self) -> None:
        self.assertEqual(self.outlines["cobit-2019"].title, "COBIT 2019")
        self.assertEqual(self.outlines["bian-14"].title, "BIAN Service Landscape 14.0.0")

    def test_the_files_spell_as_the_repository_does(self) -> None:
        # The importer americanizes the business layer, so the outline is
        # written the same way: Session Dialog, as the placement says.
        bian = self.outlines["bian-14"]
        self.assertIn("Session Dialog", {n.name for n in bian.walk()})


class TestReadingAPath(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        outlines = load_outlines(REPO)
        cls.bian, cls.cri = outlines["bian-14"], outlines["cri-2"]

    def test_a_full_path_and_a_shortened_one_find_the_same_node(self) -> None:
        whole = self.cri.resolve("Protect > Data Security (PR.DS) > PR.DS-01")
        self.assertIsNotNone(whole)
        for ref in ("Protect > PR.DS-01", "PR.DS-01", "Protect > PR.DS > PR.DS-01", "pr.ds-01"):
            with self.subTest(ref=ref):
                self.assertIs(self.cri.resolve(ref), whole)

    def test_an_ancestor_the_node_does_not_have_is_wrong(self) -> None:
        self.assertIsNone(self.cri.resolve("Detect > PR.DS-01"))
        self.assertIsNone(self.bian.resolve("Risk and Compliance > Cards > Card Authorization"))

    def test_bian_reads_below_the_service_domain(self) -> None:
        # A behavior qualifier, an operation on one, an operation on the
        # control record, and the API files' spelling of a qualifier.
        for ref, depth in (("Operations and Execution > Cards > Card Authorization / Fraud Check", 4),
                           ("Card Authorization / Fraud Check / Retrieve", 5),
                           ("Sales and Service > Servicing > Card Case / Initiate", 4),
                           ("Branch Location Management / Productand Service Planning", 4)):
            with self.subTest(ref=ref):
                node = self.bian.resolve(ref)
                self.assertIsNotNone(node)
                self.assertEqual(node.depth, depth)

    def test_a_placement_counts_toward_the_level_a_capability_answers_to(self) -> None:
        node = self.bian.resolve("Card Authorization / Fraud Check")
        self.assertEqual(self.bian.counted_under(node).name, "Card Authorization")
        # Above the counted level counts toward nothing.
        self.assertIsNone(self.bian.counted_under(self.bian.resolve("Operations and Execution > Cards")))
        found = coverage(self.cri, ["Protect > PR.DS-01", "PR.DS-02", "Detect > DE.CM-01", "Detect > PR.AA-01",
                                    "Protect"])
        self.assertEqual(found.phrase, "2 of 26 categories")
        self.assertEqual(found.elsewhere, ["Detect > PR.AA-01", "Protect"])


class TestHowAnOutlineWrites(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.outlines = load_outlines(REPO)

    def test_each_level_is_written_as_its_framework_writes_it(self) -> None:
        cri, apqc, cobit = self.outlines["cri-2"], self.outlines["apqc-pcf-7-4"], self.outlines["cobit-2019"]
        protect = cri.roots[2]
        self.assertEqual(cri.written_label(protect), "Protect")
        self.assertEqual(cri.written_label(protect.children[2]), "Data Security (PR.DS)")
        # An Extend category has no name, and is written by what it has.
        self.assertEqual(cri.written_label(cri.roots[-1].children[1]), "EX.DD")
        self.assertEqual(apqc.written_label(apqc.roots[6]), "7.0 Develop and Manage Human Capital")
        self.assertEqual(cobit.written_label(cobit.roots[0].children[1]), "EDM02 Ensured Benefits Delivery")
        self.assertEqual(cri.written_path(protect.children[2].children[0]), "Protect > Data Security (PR.DS) > PR.DS-01")

    def test_a_numbered_outline_reads_a_placement_below_where_it_stops(self) -> None:
        apqc = self.outlines["apqc-pcf-7-4"]
        self.assertEqual(apqc.resolve("9.2 Perform Revenue Accounting").id, "9.0")
        self.assertEqual(apqc.resolve("9.2.1 Process customer credit").id, "9.0")
        # A number the outline holds is never climbed: its name is wrong.
        self.assertIsNone(apqc.resolve("6.0 Develop and Manage Human Capital"))
        # Nor is a number nothing in the outline begins.
        self.assertIsNone(apqc.resolve("14.2 Manage Something Else"))
        # An outline that does not say it is numbered is read as before.
        self.assertIsNone(self.outlines["cri-2"].resolve("9.2 Perform Revenue Accounting"))


class TestALandscapeFromItsOutline(unittest.TestCase):
    """The framework landscape drawn from the outline: every box in the
    framework's order, the empty ones as gaps, each box above the counted
    level saying how much of it is reached. V20 in the design file."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.model = seeded_model()
        cls.view = next(v for v in seeded_views() if v.view_id == "framework-landscape")

    def _graph(self, framework_id: str):
        return resolve(self.model, bind(self.view, {"framework": framework_id}, self.model))

    def test_the_boxes_are_the_outlines_in_its_order(self) -> None:
        graph = self._graph("FW-CRI")
        self.assertEqual([g[0] for g in graph.groups if len(g) == 1],
                         ["Govern", "Identify", "Protect", "Detect", "Respond", "Recover", "Extend"])
        self.assertEqual(len(graph.groups), 7 + 26)
        # APQC as its numbers run, not as text sorts them: 7.0 before 10.0.
        apqc = [g[0] for g in self._graph("FW-APQC").groups]
        self.assertLess(apqc.index("7.0 Develop and Manage Human Capital"),
                        apqc.index("10.0 Acquire, Construct, and Manage Assets"))
        self.assertEqual(len(apqc), 13)

    def test_what_nothing_is_placed_in_is_a_gap(self) -> None:
        graph = self._graph("FW-CRI")
        self.assertEqual(len(graph.gaps), 26 - 17)
        self.assertIn(("Govern", "Oversight (GV.OV)"), graph.gaps)
        self.assertNotIn(("Protect", "Data Security (PR.DS)"), graph.gaps)
        self.assertEqual(graph.covers[("Govern",)], "3 of 6 categories")
        self.assertEqual(graph.covers[("Respond",)], "1 of 4 categories")
        self.assertNotIn(("Protect", "Data Security (PR.DS)"), graph.covers)
        self.assertEqual(graph.coverage, "17 of 26 categories")

    def test_a_placement_below_the_outline_is_drawn_in_its_category(self) -> None:
        graph = self._graph("FW-APQC")
        home = {n.label: n.groups for n in graph.nodes}
        self.assertEqual(home["Partner Revenue Share Settlement"], ("9.0 Manage Financial Resources",))

    def test_one_the_outline_cannot_read_is_drawn_after_it_said_plainly(self) -> None:
        outline = load_outlines(REPO)["cri-2"]
        drawn = landscape(outline, {"CAP-A": ["Protect > PR.DS-01"], "CAP-B": ["ZZ.QQ-01"]}, 2)
        self.assertEqual(drawn.homes["CAP-B"], (OUTSIDE,))
        self.assertEqual(drawn.groups[-1], (OUTSIDE,))
        self.assertEqual(drawn.coverage, "1 of 26 categories")

    def test_each_capabilitys_frameworks_as_one_cell(self) -> None:
        from terrane.outlines import framework_cells

        cells = framework_cells(self.model)
        names = {f["framework_id"]: f["name"] for f in self.model.all_of("frameworks")}
        row = next(r for r in self.model.relation_rows("capability_references_framework")
                   if r["framework_id"] == "FW-CRI")
        leaf = row["ref"].split(">")[-1].strip()
        self.assertIn("%s: %s" % (names["FW-CRI"], leaf), cells[row["capability_id"]])
        aligned = next(r for r in self.model.relation_rows("capability_aligns_to_framework"))
        self.assertIn("%s %s" % (aligned["alignment"], names[aligned["framework_id"]]), cells[aligned["capability_id"]])
        placed = {r["capability_id"] for r in self.model.relation_rows("capability_references_framework")}
        placed |= {r["capability_id"] for r in self.model.relation_rows("capability_aligns_to_framework")}
        self.assertEqual(set(cells), placed, "a capability with no framework has no cell, not an empty word")

    def test_the_model_pages_capabilities_table_carries_the_cell(self) -> None:
        import importlib.util

        from terrane.outlines import FRAMEWORKS_COLUMN, framework_cells

        spec = importlib.util.spec_from_file_location("server_fw", REPO / "80_APP" / "app" / "server.py")
        server = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server)
        table = server._entity_table(self.model, "capabilities")
        column = table["columns"][2]
        self.assertEqual((column["name"], column["derived"], column["declared"]), (FRAMEWORKS_COLUMN, True, False))
        cells = framework_cells(self.model)
        self.assertEqual({r["capability_id"]: r[FRAMEWORKS_COLUMN] for r in table["rows"]},
                         {c["capability_id"]: cells.get(c["capability_id"], "")
                          for c in self.model.all_of("capabilities")})
        self.assertNotIn(FRAMEWORKS_COLUMN, {c["name"] for c in server._entity_table(self.model, "systems")["columns"]})

    def test_the_payload_the_drawing_and_the_mermaid_carry_it(self) -> None:
        graph = self._graph("FW-CRI")
        icons = IconMap(web_dir(seeded_root()) or REPO / "80_APP" / "web")
        payload = graph_payload(self.model, graph.view, Palette(), icons, load_components(seeded_root()), graph=graph)
        groups = {e["data"]["value"]: e["data"] for e in payload["elements"] if e["data"].get("isGroup")}
        self.assertTrue(groups["Oversight (GV.OV)"]["gap"])
        self.assertEqual(groups["Govern"]["cover"], "3 of 6 categories")
        self.assertEqual(payload["coverage"], "17 of 26 categories")
        self.assertEqual(tile_meta(payload), "30 capabilities · 17 of 26 categories")
        lay = layout_tiles(payload)
        gaps = [c for c in lay.all_cards() if c.gap]
        self.assertEqual(len(gaps), 9)
        self.assertTrue(all(c.count is None and c.sub.lines == ["Nothing placed"] for c in gaps))
        # The Mermaid draws a gap as an empty box and nothing in it: a
        # "Nothing placed" node read back through the Mermaid reader as a
        # capability of that name.
        mermaid = render(graph, Palette())
        self.assertIn('["Oversight (GV.OV)"]', mermaid)
        self.assertNotIn("Nothing placed", mermaid)

    def test_a_framework_with_no_outline_is_drawn_from_its_paths(self) -> None:
        record = self.model.entities["frameworks"]["FW-CRI"]
        kept = record.pop("outline")
        try:
            graph = self._graph("FW-CRI")
            self.assertEqual(graph.gaps, frozenset())
            self.assertEqual(graph.coverage, "")
            self.assertEqual([g[0] for g in graph.groups if len(g) == 1][0], "Detect")
        finally:
            record["outline"] = kept

    def test_map_to_a_framework_is_offered_the_whole_outline(self) -> None:
        sys.path.insert(0, str(REPO / "80_APP" / "app"))
        import importlib

        import server as server_module

        importlib.reload(server_module)
        server_module.REPO_ROOT = seeded_root()
        cri = server_module.api_outline({"framework": ["FW-CRI"]}, None)
        self.assertEqual(cri["outline"], "CRI Profile 2.0")
        # From the counted level down: categories, subcategories, statements.
        self.assertEqual(len(cri["paths"]), 26 + 110 + 291)
        self.assertIn("Protect > Data Security (PR.DS) > PR.DS-01", cri["paths"])
        none = server_module.api_outline({"framework": ["FW-PCI-DSS"]}, None)
        self.assertEqual((none["outline"], none["paths"]), (None, []))


class TestAnOutlineFile(unittest.TestCase):
    def _parse(self, **changes):
        data = {"outline_id": "probe", "name": "Probe", "levels": ["Area", "Item"], "counted": "Item",
                "nodes": [{"name": "A", "nodes": [{"id": "A-1"}, {"id": "A-2", "name": "Two"}]}]}
        data.update(changes)
        return parse_outline(data, Path("probe.yaml"))

    def test_a_well_formed_one_reads(self) -> None:
        outline = self._parse()
        self.assertEqual([n.label for n in outline.counted_nodes()], ["A-1", "Two (A-2)"])

    def test_what_is_refused_says_why(self) -> None:
        cases = {
            "counted is 'Thing', which is not one of its levels": {"counted": "Thing"},
            "neither an id nor a name": {"nodes": [{"name": "A", "nodes": [{"description": "x"}]}]},
            "id A-1 twice": {"nodes": [{"name": "A", "nodes": [{"id": "A-1"}, {"id": "A-1"}]}]},
            "below its last level": {"nodes": [{"name": "A", "nodes": [{"id": "B", "nodes": [{"id": "C"}]}]}]},
            "checked is true or false": {"checked": "yes"},
            "has no nodes": {"nodes": []},
        }
        for said, changes in cases.items():
            with self.subTest(said=said):
                with self.assertRaises(OutlineError) as caught:
                    self._parse(**changes)
                self.assertIn(said, str(caught.exception))


class TestTheCheck(unittest.TestCase):
    def setUp(self) -> None:
        self.model = seeded_model()

    def _place(self, framework_id: str, ref: str, capability_id: str = "CAP-SEC") -> None:
        self.model.relations["capability_references_framework"].append(
            {"capability_id": capability_id, "framework_id": framework_id, "ref": ref, "_source": "<test>"})

    def test_the_card_issuer_has_nothing_to_find(self) -> None:
        for code in ("framework.ref_unknown", "framework.outline_unknown", "framework.outline_invalid",
                     "relation.enum"):
            with self.subTest(code=code):
                self.assertEqual(_found(self.model, code), [])

    def test_a_statement_under_the_wrong_function_says_where_it_is(self) -> None:
        self._place("FW-CRI", "Detect > PR.DS-01")
        found = _found(self.model, "framework.ref_unknown")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, "warning")
        self.assertIn("'Detect > PR.DS-01' in CRI Profile, which CRI Profile 2.0 does not have", found[0].message)
        self.assertIn("PR.DS-01 is at Protect > Data Security (PR.DS) > PR.DS-01", found[0].message)

    def test_a_service_domain_bian_lacks_is_found_and_a_names_only_list_is_not_checked(self) -> None:
        self._place("FW-BIAN", "Sales and Service > Sales > Customer Delight")
        self._place("FW-ITIL", "Service management > Happiness Management")
        found = _found(self.model, "framework.ref_unknown")
        self.assertEqual(len(found), 1)
        self.assertIn("Customer Delight", found[0].message)

    def test_an_outline_nobody_has_is_an_error(self) -> None:
        self.model.entities["frameworks"]["FW-BIAN"]["outline"] = "bian-15"
        found = _found(self.model, "framework.outline_unknown")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, "error")
        self.assertIn("names outline 'bian-15'", found[0].message)
        self.assertIn("bian-14", found[0].message)

    def test_an_alignment_is_one_of_three(self) -> None:
        self.model.relations["capability_aligns_to_framework"].append(
            {"capability_id": "CAP-SEC", "framework_id": "FW-NIST-CSF", "alignment": "Goverend by",
             "_source": "<test>"})
        found = _found(self.model, "relation.enum")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, "error")
        self.assertIn("alignment='Goverend by', expected one of Governed by, Aligned to, Informed by",
                      found[0].message)

    def test_an_estate_with_no_outlines_named_is_not_asked(self) -> None:
        for record in self.model.entities["frameworks"].values():
            record.pop("outline", None)
        self._place("FW-CRI", "Detect > PR.DS-01")
        self.assertEqual(_found(self.model, "framework.ref_unknown"), [])


class TestAnOrganizationsOwnOutline(unittest.TestCase):
    def test_an_estate_reads_one_of_its_own(self) -> None:
        scratch = Path(tempfile.mkdtemp(prefix="aac-outline-"))
        try:
            (scratch / "10_MODEL").mkdir()
            (scratch / "10_MODEL" / "model.yaml").write_text("name: Probe\n", encoding="utf-8")
            (scratch / "22_FRAMEWORKS").mkdir()
            (scratch / "22_FRAMEWORKS" / "house.yaml").write_text(
                'outline_id: house-1\nname: "House framework"\nlevels: ["Pillar"]\ncounted: "Pillar"\n'
                'nodes:\n  - name: "Resilience"\n  - name: "Trust"\n', encoding="utf-8")
            outlines = load_outlines(scratch)
            self.assertEqual(outlines["house-1"].resolve("trust").name, "Trust")
        finally:
            remove_scratch(scratch, "aac-outline-")


class TestTheGridsCoverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.model = seeded_model()
        view = next(v for v in seeded_views() if v.view_id == "frameworks")
        cls.graph = resolve(cls.model, view)
        cls.grid = matrix_of(cls.graph)
        cls.by = {c.key: c for c in cls.grid.columns}

    def test_each_framework_with_an_outline_says_how_much_of_it_the_map_reaches(self) -> None:
        # Checked by hand against the outlines on 2026-11-24: 76 distinct
        # service domains among the 193 BIAN placements; seventeen of CRI's
        # categories; APQC's 1.0, 7.0, 9.0, 10.0, 12.0 and 13.0.
        self.assertEqual(self.by["FW-BIAN"].coverage, "76 of 341 service domains")
        self.assertEqual(self.by["FW-CRI"].coverage, "17 of 26 categories")
        self.assertEqual(self.by["FW-ITIL"].coverage, "21 of 34 practices")
        self.assertEqual(self.by["FW-APQC"].coverage, "6 of 13 categories")
        self.assertEqual(self.by["FW-DMBOK"].coverage, "11 of 11 knowledge areas")
        self.assertEqual(self.by["FW-COBIT"].coverage, "0 of 40 objectives")
        # Followed, not placed in: no outline, nothing said.
        self.assertEqual((self.by["FW-PCI-DSS"].coverage, self.by["FW-BIZBOK"].coverage), ("", ""))
        self.assertEqual(self.grid.words["no_outline"], "Not counted")
        self.assertEqual(self.by["FW-BIAN"].outline, "BIAN Service Landscape 14.0.0")

    def test_every_placement_counts_not_only_the_edge_drawn(self) -> None:
        # The graph keeps one edge per capability and framework; a
        # capability in two of BIAN's service domains covers both. Counted
        # from the edges, BIAN read seventy.
        twice = {}
        for row in self.model.relation_rows("capability_references_framework"):
            if row["framework_id"] == "FW-BIAN":
                twice.setdefault(row["capability_id"], []).append(row["ref"])
        self.assertTrue(any(len(refs) > 1 for refs in twice.values()))
        edges = [e for e in self.graph.edges if e.kind == "capability_references_framework" and e.target == "FW-BIAN"]
        self.assertEqual(len(edges), len(twice))

    def test_the_markdown_and_the_drawing_say_it_too(self) -> None:
        markdown = render_table(self.graph)
        self.assertIn("| Framework covered | 76 of 341 service domains | 17 of 26 categories |", markdown)
        self.assertIn("| Capabilities placed | 158 | 30 |", markdown)
        # A framework with no outline says so, where it was left blank.
        self.assertIn("| Not counted |", markdown)
        self.assertIn("structure is not recorded here", markdown)
        svg = render_table_svg(self.graph)
        self.assertIn(">Framework covered<", svg)
        # Over two lines, so neighbors do not run together, and explained.
        self.assertIn(">counted<", svg)
        self.assertIn("structure is not recorded", svg)
        self.assertIn(">76 of 341<", svg)
        # A noun too wide for its column wraps, as the header's names do.
        self.assertIn(">practices<", svg)


if __name__ == "__main__":
    unittest.main()
