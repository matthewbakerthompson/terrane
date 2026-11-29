"""Tests for BIZBOK's rules on a capability map (AAC-12).

A capability is one thing, named for the business object it is about and
what is done with it; every domain manages a business object of its own; an
object is managed in one branch of the map. The card issuer was restructured
to these rules on 2026-11-23, upstream in process-studio, and
`fixtures/bizbok/card-issuer-map-before.csv` is its map from the day before:
what the checks found on it is pinned here, so a change to a rule shows on a
map that breaks it, not only on maps that keep it.
"""

from __future__ import annotations

import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import validate  # noqa: E402
from terrane.model import load  # noqa: E402
from terrane.validate import capability_depths, capability_name_problems  # noqa: E402

from _fixture import REPO, seeded_model, setup_shared, teardown_shared  # noqa: E402

BEFORE = Path(__file__).resolve().parent / "fixtures" / "bizbok" / "card-issuer-map-before.csv"
CODES = ("capability.name_joins_two", "capability.name_verb", "capability.no_business_object",
         "capability.object_twice")


def setUpModule() -> None:
    setup_shared()


def tearDownModule() -> None:
    teardown_shared()


def _codes(name: str) -> list:
    return [code for code, _ in capability_name_problems(name)]


def _found(model, code: str) -> list:
    return [f for f in validate.run(model).findings if f.code == code]


def _capability(model, capability_id: str, name: str, parent: str = "", **extra) -> None:
    model.entities["capabilities"][capability_id] = dict(
        {"capability_id": capability_id, "name": name, "status": "Proposed", "parent_capability_id": parent,
         "_type": "capabilities", "_source_file": "<test>"}, **extra)


class TestTheName(unittest.TestCase):
    def test_a_name_that_joins_two_things_names_two_capabilities(self) -> None:
        for name in ("Billing, Statements & Rewards", "Sell and Configure", "Contract & SLA Management",
                     "Learning, Licensing & Certification"):
            with self.subTest(name=name):
                self.assertIn("capability.name_joins_two", _codes(name))
        # "and" is a word, not three letters: Brand Management and Sandbox Testing join nothing.
        for name in ("Brand Management", "Sandbox Testing", "Standard Pricing"):
            with self.subTest(name=name):
                self.assertNotIn("capability.name_joins_two", _codes(name))

    def test_a_name_that_says_what_is_done_names_a_process(self) -> None:
        for name in ("Make", "Run the Enterprise", "Engineer Products", "Manage Customers",
                     "Service the Installed Base"):
            with self.subTest(name=name):
                self.assertEqual(_codes(name), ["capability.name_verb"])

    def test_an_activity_standing_alone_is_refused_and_one_describing_a_noun_is_not(self) -> None:
        for name in ("Marketing", "Purchasing", "Warehousing", "Managing Customers"):
            with self.subTest(name=name):
                self.assertEqual(_codes(name), ["capability.name_verb"])
        self.assertEqual(sorted(_codes("Billing, Statements & Rewards")), list(CODES[:2]))
        # The object first, then its action's usual noun, -ing or not: BIZBOK's
        # form, and BIAN's service domains' vocabulary.
        for name in ("Card Clearing", "Sanctions Screening", "Issuing Bank Relationship",
                     "Ongoing Vendor Risk Monitoring", "Building Management", "Agreement Management",
                     "Plan Management", "Service Desk", "Process Excellence"):
            with self.subTest(name=name):
                self.assertEqual(_codes(name), [])


class TestTheLevel(unittest.TestCase):
    def test_a_level_is_read_off_the_parents(self) -> None:
        model = seeded_model()
        depths = capability_depths(model)
        self.assertEqual((depths["CAP-PAY"], depths["CAP-PAY-01"], depths["CAP-PAY-01-01"]), (0, 1, 2))
        # A capability from LeanIX or a drawing brings a parent and no level.
        _capability(model, "CAP-TEST-CHILD", "Test Child", "CAP-PAY-01")
        self.assertEqual(capability_depths(model)["CAP-TEST-CHILD"], 2)

    def test_a_loop_ends_the_count_rather_than_the_run(self) -> None:
        model = seeded_model()
        _capability(model, "CAP-TEST-A", "Loop A", "CAP-TEST-B")
        _capability(model, "CAP-TEST-B", "Loop B", "CAP-TEST-A")
        depths = capability_depths(model)
        self.assertLessEqual(depths["CAP-TEST-A"], 1)
        self.assertLessEqual(depths["CAP-TEST-B"], 1)


class TestTheObjects(unittest.TestCase):
    def test_the_card_issuer_keeps_every_rule(self) -> None:
        found = [f for f in validate.run(seeded_model()).findings if f.code.startswith("capability.")]
        self.assertEqual(found, [], [f.message for f in found])

    def test_the_other_two_estates_keep_every_rule(self) -> None:
        for estate in ("thurman-health", "halbrook-flow"):
            with self.subTest(estate=estate):
                found = [f for f in validate.run(load(REPO / "90_EXAMPLE" / estate)).findings
                         if f.code.startswith("capability.")]
                self.assertEqual(found, [], [f.message for f in found])

    def test_a_domain_that_manages_nothing_is_said(self) -> None:
        model = seeded_model()
        model.relations["capability_manages_business_object"] = [
            row for row in model.relation_rows("capability_manages_business_object")
            if row["capability_id"] != "CAP-DATA"]
        found = _found(model, "capability.no_business_object")
        self.assertEqual(len(found), 1)
        self.assertIn("CAP-DATA", found[0].message)

    def test_an_object_managed_in_two_branches_is_said_once_with_both(self) -> None:
        model = seeded_model()
        model.relations["capability_manages_business_object"].append(
            {"capability_id": "CAP-FRAUD", "business_object_id": "BO-DISPUTE"})
        found = _found(model, "capability.object_twice")
        self.assertEqual(len(found), 1)
        self.assertIn("BO-DISPUTE", found[0].message)
        self.assertIn("CAP-DISPUTE and CAP-FRAUD", found[0].message)

    def test_a_capability_under_the_domain_managing_its_object_is_one_branch(self) -> None:
        model = seeded_model()
        model.relations["capability_manages_business_object"].append(
            {"capability_id": "CAP-PAY-02", "business_object_id": "BO-TRANSACTION"})
        self.assertEqual(_found(model, "capability.object_twice"), [])

    def test_an_estate_without_business_objects_is_asked_only_about_names(self) -> None:
        model = seeded_model()
        model.entities["business_objects"] = {}
        self.assertEqual(_found(model, "capability.no_business_object"), [])
        self.assertEqual(_found(model, "capability.object_twice"), [])

    def test_a_retired_capability_is_history(self) -> None:
        model = seeded_model()
        _capability(model, "CAP-TEST-OLD", "Old Things & Older Things", status="Retired")
        self.assertEqual([f for f in validate.run(model).findings if "CAP-TEST-OLD" in f.message], [])


class TestTheMapBefore(unittest.TestCase):
    """The card issuer's map on 2026-11-22, before the restructure."""

    @classmethod
    def setUpClass(cls) -> None:
        with BEFORE.open(encoding="utf-8", newline="") as handle:
            cls.rows = list(csv.DictReader(handle))

    def test_the_checks_found_what_the_owner_saw(self) -> None:
        counts = {}
        for row in self.rows:
            for code in _codes(row["name"]):
                counts[code] = counts.get(code, 0) + 1
        # 157 of 230 names joined two things; seven named an activity.
        self.assertEqual(counts, {"capability.name_joins_two": 157, "capability.name_verb": 7})

    def test_every_capability_kept_its_id(self) -> None:
        held = set(seeded_model().entities["capabilities"])
        self.assertEqual({row["capability_id"] for row in self.rows} - held, set())
        tops = [c for c, depth in capability_depths(seeded_model()).items() if depth == 0]
        self.assertEqual((len(self.rows), sum(1 for r in self.rows if not r["parent_capability_id"]), len(tops)),
                         (230, 22, 29))


if __name__ == "__main__":
    unittest.main()
