"""Tests for business objects: what the business keeps records about, apart
from the stores that keep it.

The type is where BIZBOK's information map, BIAN's control records, CSDM's
Information Object and ArchiMate's Business Object meet, so most of what is
checked here is that each of those doors reads and writes it as the same
thing, and that the sample's stores each say what they hold.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import archimate_import, drawio_import, impact, render_archimate, render_drawio  # noqa: E402
from terrane.query import bind, resolve  # noqa: E402
from terrane.schema import ENTITY_TYPES, RELATION_TYPES  # noqa: E402
from terrane.validate import ID_PREFIXES  # noqa: E402

from _fixture import seeded_model, seeded_views, setup_shared, teardown_shared  # noqa: E402


def setUpModule() -> None:
    setup_shared()


def tearDownModule() -> None:
    teardown_shared()


class TestContract(unittest.TestCase):
    """The type and its four joins, as AAC-07 declares them."""

    def test_it_is_an_extension_with_its_own_ids(self) -> None:
        spec = ENTITY_TYPES["business_objects"]
        self.assertTrue(spec.extension)
        self.assertEqual((spec.pk, spec.folder, spec.label),
                         ("business_object_id", "business_objects", "business object"))
        self.assertEqual(ID_PREFIXES["business_objects"], "BO-")

    def test_its_parent_is_another_business_object(self) -> None:
        # BIZBOK's information map is a tree of concepts, and the levels code
        # reads a type with a `parent_` reference to itself as one with levels.
        fields = {f.name: f for f in ENTITY_TYPES["business_objects"].fields}
        self.assertEqual(fields["parent_business_object_id"].ref, "business_objects")
        self.assertEqual(fields["owner_org_id"].ref, "org_units")

    def test_the_four_joins_run_to_it_and_carry_no_qualifier(self) -> None:
        expected = {
            "capability_manages_business_object": ("capabilities", "capability_id"),
            "system_uses_business_object": ("systems", "system_id"),
            "data_asset_holds_business_object": ("data_assets", "data_asset_id"),
            "interface_carries_business_object": ("interfaces", "interface_id"),
        }
        for name, (left, column) in expected.items():
            spec = RELATION_TYPES[name]
            with self.subTest(relation=name):
                self.assertEqual((spec.left, spec.left_column, spec.right, spec.right_column),
                                 (left, column, "business_objects", "business_object_id"))
                self.assertTrue(spec.extension)
                self.assertIsNone(spec.qualifier)


class TestTheDoors(unittest.TestCase):
    """ArchiMate and draw.io name it one thing, and the readers take it back."""

    def test_archimate_writes_a_business_object_and_a_store_realizing_it(self) -> None:
        self.assertEqual(render_archimate.ELEMENT_TYPES["business_objects"], "BusinessObject")
        self.assertEqual(render_archimate.RELATIONSHIPS["data_asset_holds_business_object"],
                         ("Realization", False))

    def test_the_readers_no_longer_fold_it_into_a_data_asset(self) -> None:
        # Until the type existed, a drawing's business object came in as a
        # data asset, and the store and its subject were one record.
        self.assertEqual(archimate_import.ELEMENT_TYPES["businessobject"], ("business_objects", ""))
        self.assertEqual(archimate_import.ELEMENT_TYPES["dataobject"], ("data_assets", ""))
        style = render_drawio.TYPE_STYLES["business_objects"]
        found = [t for pattern, t in drawio_import.SHAPE_TYPES if pattern.search(style)]
        self.assertEqual(found[:1], ["business_objects"])

    def test_impact_runs_from_the_store_to_what_it_holds(self) -> None:
        # Retire the store and the object has lost a place it is kept; a
        # system that uses an object depends on it.
        self.assertEqual(impact.DEPENDENCY_DIRECTION["data_asset_holds_business_object"], "reverse")
        self.assertEqual(impact.DEPENDENCY_DIRECTION["system_uses_business_object"], "forward")


class TestTheSample(unittest.TestCase):
    """The card issuer's objects, read from the seed the tests share."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.model = seeded_model()
        cls.objects = {r["business_object_id"]: r for r in cls.model.all_of("business_objects")}

    def test_every_store_says_what_it_holds(self) -> None:
        held = {r["data_asset_id"] for r in self.model.relations["data_asset_holds_business_object"]}
        stores = {r["data_asset_id"] for r in self.model.all_of("data_assets")}
        self.assertEqual(sorted(stores - held), [])

    def test_every_object_has_an_owner_and_a_tree_without_a_loop(self) -> None:
        self.assertGreaterEqual(len(self.objects), 35)
        for oid, record in self.objects.items():
            with self.subTest(object=oid):
                self.assertTrue(record.get("owner_org_id"))
                seen, at = set(), oid
                while at:
                    self.assertNotIn(at, seen)
                    seen.add(at)
                    at = self.objects[at].get("parent_business_object_id")

    def test_the_view_reaches_the_systems_through_the_stores(self) -> None:
        view = next(v for v in seeded_views() if v.view_id == "business-object-context")
        graph = resolve(self.model, bind(view, {"business_object": "BO-CARD-ACCOUNT"}))
        kinds = {n.entity_type for n in graph.nodes}
        self.assertEqual(kinds, {"business_objects", "capabilities", "data_assets", "systems"})
        self.assertIn("SYS-CORE-LEDGER", {n.key for n in graph.nodes})

    def test_a_broad_object_brings_its_narrower_ones_alone(self) -> None:
        # The parent step runs last: first, a party's diagram drew every
        # subtype's stores and systems, thirty-nine boxes for an object no
        # store held. Its narrower objects come, and since 2026-11-23 the
        # capability that manages it, master data management, and since
        # 2026-11-25 its own store, the party master, with the systems that
        # read and write it; no store or system of a subtype does.
        view = next(v for v in seeded_views() if v.view_id == "business-object-context")
        graph = resolve(self.model, bind(view, {"business_object": "BO-PARTY"}))
        self.assertEqual({n.key for n in graph.nodes if n.entity_type == "capabilities"}, {"CAP-DATA-10"})
        own = {r["data_asset_id"] for r in self.model.relation_rows("data_asset_holds_business_object")
               if r["business_object_id"] == "BO-PARTY"}
        self.assertEqual({n.key for n in graph.nodes if n.entity_type == "data_assets"}, own)
        users = {r["system_id"] for r in self.model.relation_rows("system_reads_writes") if r["data_asset_id"] in own}
        self.assertEqual({n.key for n in graph.nodes if n.entity_type == "systems"}, users)


if __name__ == "__main__":
    unittest.main()
