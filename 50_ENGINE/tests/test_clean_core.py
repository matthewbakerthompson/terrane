"""Tests for the clean core: a bought core kept as its vendor ships it.

The rule is the method's and names no vendor: a system tagged `clean-core` is
reached only through interfaces the vendor publishes or still supports, by
way of the integration platform, and is extended beside itself, never inside.
SAP's clean-core levels say the same of S/4HANA. The tests tag the seeded
card issuer's ledger to ask the questions, since the sample keeps no core
clean and should not be told it does.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import validate  # noqa: E402
from terrane.blocks import load_blocks, load_components, load_patterns  # noqa: E402
from terrane.connections import CORE_ACCESS, load_connections, parse_connection  # noqa: E402
from terrane.library import LibraryError  # noqa: E402

from _fixture import REPO, seeded_model, setup_shared, teardown_shared  # noqa: E402

CORE = "SYS-CORE-LEDGER"


def setUpModule() -> None:
    setup_shared()


def tearDownModule() -> None:
    teardown_shared()


def _clean(model) -> None:
    ledger = model.entities["systems"][CORE]
    ledger["tags"] = list(ledger.get("tags") or []) + ["clean-core"]


def _interface(model, interface_id: str, source: str, target: str, style: str, protocol: str, **extra) -> None:
    model.entities["interfaces"][interface_id] = dict(
        {"interface_id": interface_id, "name": interface_id, "status": "Active", "source_system_id": source,
         "target_system_id": target, "integration_style": style, "protocol": protocol,
         "_type": "interfaces", "_source_file": "<test>"}, **extra)


def _system(model, system_id: str, **extra) -> None:
    model.entities["systems"][system_id] = dict(
        {"system_id": system_id, "name": system_id, "status": "Active", "owner_org_id": "ORG-PAYMENTS",
         "criticality": "Medium", "_type": "systems", "_source_file": "<test>"}, **extra)


def _found(model, code: str) -> list:
    return [f for f in validate.run(model).findings if f.code == code]


class TestTheLibrary(unittest.TestCase):
    def test_a_kind_says_how_it_reaches_a_core_in_four_words(self) -> None:
        self.assertEqual(CORE_ACCESS, ("Published", "Classic", "Internal", "Modification"))
        kinds = load_connections(REPO)
        self.assertEqual(kinds["api-call"].core_access, "Published")
        self.assertEqual(kinds["event"].core_access, "Published")
        self.assertEqual(kinds["database-extract"].core_access, "Internal")
        self.assertEqual(kinds["change-data-capture"].core_access, "Internal")
        self.assertEqual(kinds["log-stream"].core_access, "", "a kind need not say")
        with self.assertRaises(LibraryError):
            parse_connection({"connection_id": "x", "name": "X", "integration_style": "Batch",
                              "protocols": ["FTP"], "core_access": "Level A"})

    def test_the_pattern_and_its_block_name_no_vendor(self) -> None:
        pattern = load_patterns(REPO)["clean-core-extension"]
        self.assertEqual(list(pattern.blocks), ["side-by-side-extension"])
        block = load_blocks(REPO)["side-by-side-extension"]
        self.assertEqual({p.component for p in block.provides},
                         {"extension-platform", "ipaas", "event-bus", "identity-provider"})

    def test_sap_is_a_product_of_the_kinds_and_never_the_first_choice(self) -> None:
        """A block's product is the provider's first choice; SAP's are named
        last, so nothing the card issuer resolves changes."""
        kinds = load_components(REPO)
        # Not master data management: naming SAP's there moved the health
        # system's patient index off it in the type suggestions, and a
        # system of the kind can name its product itself.
        for kind_id, product in (("ipaas", "SAP Integration Suite"), ("warehouse", "SAP Datasphere"), ("event-bus", "SAP Advanced Event Mesh"),
                                 ("supply-chain-planning", "SAP Integrated Business Planning"),
                                 ("process-intelligence", "SAP Signavio"),
                                 ("extension-platform", "SAP Business Technology Platform")):
            with self.subTest(kind=kind_id):
                saas = kinds[kind_id].providers["SaaS"]
                self.assertIn(product, saas)
        self.assertTrue(kinds["ipaas"].providers["SaaS"].startswith("MuleSoft"))
        self.assertIn("SAP ECC", kinds["erp"].providers["On-prem"])


class TestTheChecks(unittest.TestCase):
    def test_silent_until_a_core_is_tagged(self) -> None:
        model = seeded_model()
        _interface(model, "INT-TEST-REACH", "SYS-CRM", CORE, "Batch", "TDS")
        self.assertFalse({f.code for f in validate.run(model).findings if f.code.startswith("clean_core.")})

    def test_reaching_into_the_tables_is_reported_and_a_classic_interface_is_not(self) -> None:
        model = seeded_model()
        _clean(model)
        _interface(model, "INT-TEST-REACH", "SYS-CRM", CORE, "Batch", "TDS")
        found = [f for f in _found(model, "clean_core.reach_in") if "INT-TEST-REACH" in f.message]
        self.assertEqual(len(found), 1)
        self.assertIn("by scheduled extract, which is internal access", found[0].message)
        # A request on a queue says nothing of the core; nor does a kind
        # with no core_access: only Internal and Modification are reported.
        self.assertNotIn("INT-TEST-REACH", " ".join(f.message for f in _found(model, "clean_core.in_core")))

    def test_point_to_point_is_asked_only_where_there_is_a_platform(self) -> None:
        model = seeded_model()
        _clean(model)
        # The lending product's integration hub is the sample's one
        # platform; without it there is none, and nothing is asked.
        model.entities["systems"]["SYS-LENDING-HUB"].pop("component_type")
        _interface(model, "INT-TEST-DIRECT", "SYS-CRM", CORE, "Request-response", "HTTPS")
        self.assertEqual([f for f in _found(model, "clean_core.point_to_point") if "INT-TEST-DIRECT" in f.message], [])
        _system(model, "SYS-TEST-IPAAS", component_type="ipaas")
        _interface(model, "INT-TEST-VIA", "SYS-TEST-IPAAS", CORE, "Request-response", "HTTPS")
        messages = " ".join(f.message for f in _found(model, "clean_core.point_to_point"))
        self.assertIn("INT-TEST-DIRECT joins SYS-CRM to SYS-CORE-LEDGER directly", messages)
        self.assertNotIn("INT-TEST-VIA", messages)
        # A direct interface that records the pattern it applies is a
        # design written down, and is not asked.
        model.entities["interfaces"]["INT-TEST-DIRECT"]["patterns"] = ["analytics-landing-zone"]
        self.assertNotIn("INT-TEST-DIRECT", " ".join(f.message for f in _found(model, "clean_core.point_to_point")))

    def test_an_extension_beside_the_core_may_call_its_published_interface(self) -> None:
        model = seeded_model()
        _clean(model)
        _system(model, "SYS-TEST-IPAAS", component_type="ipaas")
        _system(model, "SYS-TEST-EXT", extends_system_id=CORE)
        _interface(model, "INT-TEST-EXT", "SYS-TEST-EXT", CORE, "Request-response", "HTTPS")
        codes = {(f.code, f.message.split()[1]) for f in validate.run(model).findings if f.code.startswith("clean_core.")}
        self.assertNotIn(("clean_core.point_to_point", "INT-TEST-EXT"), codes)
        self.assertNotIn(("clean_core.in_core", "SYS-TEST-EXT"), codes)

    def test_an_extension_with_no_interface_to_its_core_is_built_inside_it(self) -> None:
        model = seeded_model()
        _clean(model)
        _system(model, "SYS-TEST-EXIT", extends_system_id=CORE)
        found = _found(model, "clean_core.in_core")
        self.assertEqual([f.message for f in found],
                         ["system SYS-TEST-EXIT extends SYS-CORE-LEDGER and reaches it by no interface, "
                          "so it is built inside the core"])
        model.entities["systems"]["SYS-TEST-EXIT"]["status"] = "Retired"
        self.assertEqual(_found(model, "clean_core.in_core"), [])

    def test_a_retired_interface_is_history(self) -> None:
        model = seeded_model()
        _clean(model)
        _interface(model, "INT-TEST-OLD", "SYS-CRM", CORE, "Batch", "TDS", status="Retired")
        self.assertFalse([f for f in _found(model, "clean_core.reach_in") if "INT-TEST-OLD" in f.message])


if __name__ == "__main__":
    unittest.main()
