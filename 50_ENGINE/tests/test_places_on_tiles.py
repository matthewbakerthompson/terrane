"""Where a capability sits in a framework, said on its tile (AAC-04, AAC-12).

On 2026-11-29 the owner looked at the card issuer's capability map and saw a
page of "... Management" boxes mapped to nothing. They were mapped: 158 of
the 266 capabilities carry a BIAN placement, but the map showed a framework
as a colored dot, so a reader saw BIZBOK's naming form and no BIAN at all.
A map whose view names a lens (`style.lens`) now opens on that framework,
and a tile placed in it says where under its name: the node at the level
the framework is counted at, a BIAN service domain rather than a qualifier
of one. These tests hold the words, the payload that carries them, the
Python drawing that shows them as the app opens, and the check on a lens
that names nothing.
"""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import validate  # noqa: E402
from terrane.blocks import load_components  # noqa: E402
from terrane.draw.svg import lens_rows  # noqa: E402
from terrane.draw.tiles import PLACE_LINES, layout_tiles, lens_of, place_line, through_lens  # noqa: E402
from terrane.icons import IconMap, web_dir  # noqa: E402
from terrane.outlines import load_outlines, place_name  # noqa: E402
from terrane.palette import Palette  # noqa: E402
from terrane.payload import graph_payload  # noqa: E402
from terrane.query import parse_view, resolve  # noqa: E402

from _fixture import REPO, seeded_model, seeded_root, seeded_views, setup_shared, teardown_shared  # noqa: E402


def setUpModule() -> None:
    setup_shared()


def tearDownModule() -> None:
    teardown_shared()


def _payload(model, view):
    icons = IconMap(web_dir(seeded_root()) or REPO / "80_APP" / "web")
    return graph_payload(model, view, Palette(), icons, load_components(seeded_root()), graph=resolve(model, view))


def _nodes(payload) -> dict:
    return {e["data"]["id"]: e["data"] for e in payload["elements"]
            if not e["data"].get("isGroup") and not e["data"].get("source")}


def _map_view(**style):
    """The shipped map's own view, its style overridden."""
    data = {"view_id": "probe-map", "title": "Probe", "kind": "map", "group_by": ["parent_capability_id"],
            "scope": {"include": [{"type": "capabilities", "where": {"capability_level": ["L1"]}}]},
            "edges": [], "style": dict({"color_by": "strategic_importance",
                                        "marks": "capability_references_framework"}, **style)}
    return parse_view(data)


class TestThePlaceName(unittest.TestCase):
    """A placement in a few words."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.outlines = load_outlines(seeded_root())

    def test_a_service_domain_is_its_own_name(self) -> None:
        self.assertEqual(place_name(self.outlines["bian-14"],
                                    "Sales and Service > Sales > Customer Offer"), "Customer Offer")

    def test_a_qualifier_reads_as_its_service_domain(self) -> None:
        # The level BIAN's coverage is counted at, so a tile placed on a
        # domain and two of its qualifiers says the domain once.
        self.assertEqual(place_name(self.outlines["bian-14"],
                                    "Operations and Execution > Loans and Deposits > Term Deposit / Interest"),
                         "Term Deposit")

    def test_another_framework_says_its_counted_level_as_it_writes_it(self) -> None:
        # The CRI Profile is counted at the category, written as NIST does.
        self.assertEqual(place_name(self.outlines["cri-2"], "Protect > Data Security (PR.DS) > PR.DS-01"),
                         "Data Security (PR.DS)")

    def test_without_an_outline_the_last_step_before_a_qualifier(self) -> None:
        self.assertEqual(place_name(None, "Area > Domain > Service Domain / Qualifier"), "Service Domain")
        self.assertEqual(place_name(None, "Data Quality"), "Data Quality")

    def test_a_path_the_outline_cannot_read_falls_back_to_its_words(self) -> None:
        self.assertEqual(place_name(self.outlines["bian-14"], "Nowhere > Made Up Domain / Step"), "Made Up Domain")


class TestThePayload(unittest.TestCase):
    """What the map's payload carries: each node's places by framework, and
    the lens the map opens on."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.model = seeded_model()
        cls.view = {v.view_id: v for v in seeded_views()}["capability-map"]
        cls.payload = _payload(cls.model, cls.view)
        cls.nodes = _nodes(cls.payload)

    def test_the_shipped_map_opens_on_bian(self) -> None:
        self.assertEqual(self.view.style.get("lens"), "FW-BIAN")
        self.assertEqual(self.payload["marks"]["lens"], "FW-BIAN")

    def test_a_tile_carries_its_service_domains_in_the_models_order(self) -> None:
        offer = next(d for d in self.nodes.values() if d["label"] == "Offer Management")
        self.assertEqual(offer["places"]["FW-BIAN"], ["Customer Offer", "Product Matching"])

    def test_a_domain_and_its_qualifier_are_said_once(self) -> None:
        rows = [r for r in self.model.relation_rows("capability_references_framework")
                if r["framework_id"] == "FW-BIAN" and " / " in str(r["ref"]) and r["capability_id"] in self.nodes]
        self.assertTrue(rows, "a level-1 capability placed on a qualifier")
        for row in rows:
            said = self.nodes[row["capability_id"]]["places"]["FW-BIAN"]
            self.assertEqual(len(said), len(set(said)), row["capability_id"])
            self.assertFalse(any(" / " in s for s in said), row["capability_id"])

    def test_every_placed_node_has_a_place_for_each_mark(self) -> None:
        for key, d in self.nodes.items():
            self.assertEqual(sorted(d["places"]), sorted(d["marks"]), key)

    def test_a_lens_nothing_carries_opens_on_all(self) -> None:
        payload = _payload(self.model, _map_view(lens="FW-NOWHERE"))
        self.assertIsNone(payload["marks"]["lens"])
        self.assertEqual(lens_of(payload), "")

    def test_a_view_without_marks_carries_no_places(self) -> None:
        view = parse_view({"view_id": "probe-plain", "title": "Plain", "kind": "map",
                           "scope": {"include": [{"type": "capabilities",
                                                  "where": {"capability_level": ["L1"]}}]},
                           "edges": [], "style": {"color_by": "strategic_importance"}})
        payload = _payload(self.model, view)
        self.assertIsNone(payload["marks"])
        self.assertTrue(all(d["places"] is None for d in _nodes(payload).values()))


class TestWhatIsNotAPlace(unittest.TestCase):
    """The review's findings of 2026-11-29, each held."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.model = seeded_model()

    def test_a_framework_side_node_is_said_by_the_outline(self) -> None:
        view = parse_view({"view_id": "probe-fw", "title": "Frameworks", "kind": "map",
                           "scope": {"include": [{"type": "frameworks"}]}, "edges": [],
                           "style": {"marks": "capability_references_framework"}})
        cri = _nodes(_payload(self.model, view))["FW-CRI"]["places"]
        said = [s for places in cri.values() for s in places]
        self.assertTrue(said)
        # A category as NIST writes it, never a bare statement id.
        self.assertFalse(any(re.fullmatch(r"[A-Z]{2}\.[A-Z]{2}-\d+", s) for s in said), said)

    def test_a_controls_basis_is_not_a_place(self) -> None:
        payload = _payload(self.model, _map_view(marks="capability_governed_by_control"))
        self.assertTrue(payload["marks"])
        self.assertTrue(all(not d["places"] for d in _nodes(payload).values()))

    def test_a_map_drawn_for_a_subject_keeps_its_lens(self) -> None:
        # The framework landscape's `lens: "{framework}"`, filled by its
        # subject, was dropped here and drew on the sheet alone (the review
        # of 2026-11-30); a lens nothing carries is still no lens.
        view = {v.view_id: v for v in seeded_views()}["capability-map"]
        bound = view._replace(parameters=[object()])
        from terrane.payload import _lens
        self.assertEqual(_lens(bound, [{"key": "FW-BIAN"}]), "FW-BIAN")
        self.assertIsNone(_lens(bound, [{"key": "FW-CRI"}]))

    def test_a_packed_picture_has_no_lens_row(self) -> None:
        view = {v.view_id: v for v in seeded_views()}["capability-map"]
        payload = _payload(self.model, view)
        payload["elements"].append({"data": {"id": "e-probe", "source": "CAP-ACQ-01", "target": "CAP-ACQ-02",
                                             "kind": "probe"}})
        self.assertEqual(lens_rows(payload), [])

    def test_a_lens_naming_a_capability_warns(self) -> None:
        said = [f.message for f in validate._check_lenses(self.model, [_map_view(lens="CAP-ACQ-01")])]
        self.assertEqual(len(said), 1)

    def test_the_editable_exports_lay_out_without_the_lens(self) -> None:
        view = {v.view_id: v for v in seeded_views()}["capability-map"]
        lay = layout_tiles(_payload(self.model, view), 1240, lens=False)
        self.assertFalse(any(t.data.get("place") or t.data.get("lensOff") for t in lay.all_tiles()))
        self.assertTrue(all(t.tech is None for t in lay.all_tiles()))


class TestTheDrawingAsTheAppOpens(unittest.TestCase):
    """The Python map is the app's on opening: the place line in place of the
    technology line, and the unplaced tiles faded."""

    @classmethod
    def setUpClass(cls) -> None:
        model = seeded_model()
        cls.payload = _payload(model, {v.view_id: v for v in seeded_views()}["capability-map"])

    def test_through_the_lens(self) -> None:
        seen = _nodes(through_lens(self.payload))
        for key, d in _nodes(self.payload).items():
            placed = "FW-BIAN" in d["marks"]
            self.assertEqual(seen[key]["lensOff"], not placed, key)
            if placed:
                self.assertTrue(seen[key]["place"], key)
                self.assertEqual(seen[key]["tech"], place_line(d, "FW-BIAN"), key)

    def test_a_map_with_no_lens_is_handed_back(self) -> None:
        plain = dict(self.payload, marks=dict(self.payload["marks"], lens=None))
        self.assertIs(through_lens(plain), plain)

    def test_a_place_line_wraps_to_two_and_no_further(self) -> None:
        lay = layout_tiles(self.payload, 1240)
        placed = [t for t in lay.all_tiles() if t.data.get("place")]
        self.assertTrue(placed)
        self.assertTrue(all(1 <= len(t.tech.lines) <= PLACE_LINES for t in placed))
        self.assertTrue(all(t.tech is None for t in lay.all_tiles() if t.data.get("lensOff")))

    def test_the_sheet_says_what_the_line_is(self) -> None:
        rows = lens_rows(self.payload)
        self.assertEqual(len(rows), 1)
        nodes = _nodes(self.payload)
        placed = sum(1 for d in nodes.values() if "FW-BIAN" in d["marks"])
        words = [k["text"] for k in rows[0]["keys"]]
        self.assertIn("· %d" % placed, words[0])
        self.assertIn("· %d" % (len(nodes) - placed), words[1])

    def test_the_stylesheet_clamps_where_python_does(self) -> None:
        css = (REPO / "80_APP" / "web" / "styles.css").read_text(encoding="utf-8")
        rule = re.search(r"\.tile-sub\.is-place\s*\{([^}]*)\}", css)
        self.assertIsNotNone(rule, ".tile-sub.is-place in styles.css")
        self.assertIn("-webkit-line-clamp: %d" % PLACE_LINES, rule.group(1))


class TestTheLensCheck(unittest.TestCase):
    """`view.lens`: a lens naming nothing the estate places in, or a lens on
    a map with no marks."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.model = seeded_model()

    def _codes(self, view) -> list:
        return [f.message for f in validate._check_lenses(self.model, [view])]

    def test_the_shipped_lens_is_quiet(self) -> None:
        self.assertEqual(self._codes(_map_view(lens="FW-BIAN")), [])

    def test_a_lens_nothing_points_at(self) -> None:
        said = self._codes(_map_view(lens="FW-BAIN"))
        self.assertEqual(len(said), 1)
        self.assertIn("FW-BAIN", said[0])

    def test_a_lens_without_marks(self) -> None:
        view = _map_view(lens="FW-BIAN")
        view.style.pop("marks")
        self.assertEqual(len(self._codes(view)), 1)

    def test_none_of_the_three_estates_warns(self) -> None:
        found = [f for f in validate.run(self.model).findings if f.code == "view.lens"]
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
