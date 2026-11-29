"""LeanIX's export through a mapping, and what reading it took.

A portfolio tool's export says more per row than one record: an application
row names the capabilities it realizes and the components it runs on, and an
interface row names a provider and any number of consumers. The tests hold
the four mapping keys that read the rest (`relations`, `each`, `skip_rows`,
`path_separator`), dates read as quarters, the sample in `60_SOURCES/leanix/`
coming in whole, and the sample's workbooks staying the generator's.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import importer, inventory, validate  # noqa: E402
from terrane import model as model_module  # noqa: E402
from terrane.loader import read_data_file  # noqa: E402
from terrane.schema import ENTITY_TYPES  # noqa: E402

from _fixture import REPO, remove_scratch  # noqa: E402

SAMPLE = REPO / "60_SOURCES" / "leanix"


def _estate(case: unittest.TestCase, prefix: str = "aac-leanix-") -> Path:
    """An empty model holding the one owner the mapping gives everything."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    case.addCleanup(remove_scratch, root, prefix)
    (root / "10_MODEL" / "org_units").mkdir(parents=True)
    (root / "10_MODEL" / "org_units" / "ORG-IT.yaml").write_text(
        "org_unit_id: ORG-IT\nname: Information Technology\nstatus: Active\n", encoding="utf-8")
    return root


class TestTheSample(unittest.TestCase):
    """Halbrook's workbooks, as shipped, into an empty model."""

    def setUp(self) -> None:
        self.root = _estate(self)
        self.outcome = importer.import_csv(self.root, SAMPLE, model_module.load(self.root),
                                           mapping=SAMPLE / "mapping.yaml")
        self.model = model_module.load(self.root)

    def test_everything_is_placed(self) -> None:
        self.assertEqual(self.outcome.held, [])
        self.assertEqual(self.outcome.conflicts, [])
        self.assertEqual(self.outcome.skipped, [], "every column is mapped or ignored")
        self.assertEqual(
            {k: v for k, v in self.outcome.imported.items()},
            {"systems": 19, "offered_interfaces": 12, "interfaces": 15, "capabilities": 29, "business_objects": 9,
             "tech_services": 8, "system_realizes_capability": 25, "system_uses_tech_service": 15,
             "system_uses_business_object": 20, "interface_carries_business_object": 17})

    def test_the_gate_finds_nothing_wrong_with_a_record(self) -> None:
        self.assertEqual([f.format() for f in validate.run(self.model).errors], [])

    def test_leanix_values_are_the_models(self) -> None:
        ecc = self.model.entities["systems"]["SYS-SAP-ECC"]
        self.assertEqual((ecc["criticality"], ecc["service_tier"]), ("High", "Tier 1"))
        self.assertEqual((ecc["functional_fit"], ecc["technical_fit"]), ("Appropriate", "Inappropriate"))
        cloud = self.model.entities["systems"]["SYS-SALESFORCE-SALES-CLOUD"]
        self.assertEqual(cloud["technical_fit"], "Fully appropriate")
        # The fact sheet's own id, where a later export's rows find it, and
        # not where the reconcile reads a ServiceNow sys_id.
        self.assertRegex(ecc["source_key"], r"^leanix:[0-9a-f-]{36}$")
        self.assertFalse(ecc.get("cmdb_ci_sys_id"))

    def test_a_child_extends_its_parent(self) -> None:
        self.assertEqual(self.model.entities["systems"]["SYS-WARRANTY-CLAIMS"]["extends_system_id"], "SYS-SAP-ECC")

    def test_a_display_name_finds_the_record_by_its_own_name(self) -> None:
        caps = self.model.entities["capabilities"]
        self.assertEqual(caps["CAP-ORDER-MANAGEMENT"]["parent_capability_id"], "CAP-SALES")
        realized = {(r["system_id"], r["capability_id"]) for r in self.model.relation_rows("system_realizes_capability")}
        self.assertIn(("SYS-SAP-ECC", "CAP-ORDER-MANAGEMENT"), realized)

    def test_an_interface_is_offered_and_each_consumer_connects_through_it(self) -> None:
        offered = self.model.entities["offered_interfaces"]["OI-ECC-SALES-ORDER-SERVICE"]
        self.assertEqual(offered["system_id"], "SYS-SAP-ECC")
        through = {k: v for k, v in self.model.entities["interfaces"].items()
                   if v.get("offered_interface_id") == "OI-ECC-SALES-ORDER-SERVICE"}
        self.assertEqual(sorted(through), ["INT-ECC-SALES-ORDER-SERVICE-DISTRIBUTOR-PORTAL",
                                           "INT-ECC-SALES-ORDER-SERVICE-EDI-GATEWAY",
                                           "INT-ECC-SALES-ORDER-SERVICE-SALESFORCE-CPQ"])
        cpq = through["INT-ECC-SALES-ORDER-SERVICE-SALESFORCE-CPQ"]
        self.assertEqual((cpq["source_system_id"], cpq["target_system_id"]), ("SYS-SALESFORCE-CPQ", "SYS-SAP-ECC"))
        self.assertEqual(cpq["name"], "ECC Sales Order Service (Salesforce CPQ)")
        # A consumer named with its parent, the way LeanIX writes a child.
        claim = self.model.entities["interfaces"]["INT-WARRANTY-CLAIM-INTAKE-WARRANTY-CLAIMS"]
        self.assertEqual(claim["source_system_id"], "SYS-WARRANTY-CLAIMS")

    def test_a_second_run_writes_nothing(self) -> None:
        again = importer.import_csv(self.root, SAMPLE, model_module.load(self.root), mapping=SAMPLE / "mapping.yaml")
        self.assertEqual(again.written, [])
        self.assertTrue(again.conflicts)


class TestTheWorkbooks(unittest.TestCase):
    def test_they_are_what_the_generator_writes(self) -> None:
        sys.path.insert(0, str(REPO / "50_ENGINE" / "tools"))
        import make_leanix_sample

        out = Path(tempfile.mkdtemp(prefix="aac-leanix-gen-"))
        self.addCleanup(remove_scratch, out, "aac-leanix-gen-")
        for path in make_leanix_sample.write(out):
            with self.subTest(path.name):
                self.assertEqual(path.read_bytes(), (SAMPLE / path.name).read_bytes())

    def test_the_keys_are_leanix_and_the_translations_sit_under_them(self) -> None:
        from terrane.excel_import import sheet_table

        _name, header, body, _sheets = sheet_table((SAMPLE / "applications.xlsx").read_bytes())
        self.assertEqual(header[:4], ["id", "type", "name", "displayName"])
        self.assertIn("relApplicationToITComponent", header)
        self.assertEqual(body[0][1][:4], ["ID", "Type", "Name", "Display Name"])

    def test_the_mapping_reads_with_both_readers_and_names_only_what_it_may(self) -> None:
        mapping = inventory.load_mapping(SAMPLE / "mapping.yaml")
        self.assertEqual(sorted(mapping), ["business_objects", "capabilities", "interfaces", "offered_interfaces",
                                           "systems", "tech_services"])
        raw = read_data_file(SAMPLE / "mapping.yaml")
        self.assertEqual(raw["source"], "LeanIX")
        for kind, spec in raw.items():
            if kind not in ("description", "source"):
                self.assertTrue(set(spec) <= set(inventory.TYPE_KEYS), kind)


class TestTheKeys(unittest.TestCase):
    """Each key on a small inventory of its own."""

    def _apply(self, mapping: dict, files: dict, prefix: str = "aac-keys-"):
        source = Path(tempfile.mkdtemp(prefix=prefix))
        self.addCleanup(remove_scratch, source, prefix)
        for name, text in files.items():
            (source / name).write_text(text, encoding="utf-8")
        root = _estate(self)
        return inventory.apply(inventory.parse_mapping(mapping), source, model_module.load(root))

    APPS = ("id,name,parts,owner\nID,Name,Parts,Owner\n"
            "A1,Ledger,Database;Runtime,ORG-IT\nA2,Portal,Runtime;Nothing Like It,ORG-IT\n")
    PARTS = "id,name\nID,Name\nT1,Database\nT2,Runtime\n"

    def _apps(self, **extra) -> dict:
        spec = {"file": "apps.csv", "skip_rows": 1, "code": "id", "id": {"prefix": "SYS-", "from": "name"},
                "columns": {"name": "name", "owner": "owner_org_id"},
                "defaults": {"status": "Active", "criticality": "Low"},
                "relations": {"parts": "system_uses_tech_service"}}
        spec.update(extra)
        return {"source": "LeanIX", "systems": spec,
                "tech_services": {"file": "parts.csv", "skip_rows": 1, "code": "id",
                                  "id": {"prefix": "TS-", "from": "name"}, "columns": {"name": "name"},
                                  "defaults": {"status": "Active"}}}

    def test_the_labels_row_is_not_a_record(self) -> None:
        mapped = self._apply(self._apps(), {"apps.csv": self.APPS, "parts.csv": self.PARTS})
        self.assertEqual(sorted(r["system_id"] for r in mapped.rows["systems"]), ["SYS-LEDGER", "SYS-PORTAL"])

    def test_a_name_that_resolves_to_nothing_leaves_out_its_row_and_not_the_record(self) -> None:
        mapped = self._apply(self._apps(), {"apps.csv": self.APPS, "parts.csv": self.PARTS})
        rows = {(r["system_id"], r["tech_service_id"]) for r in mapped.relations["system_uses_tech_service"]}
        self.assertEqual(rows, {("SYS-LEDGER", "TS-DATABASE"), ("SYS-LEDGER", "TS-RUNTIME"),
                                ("SYS-PORTAL", "TS-RUNTIME")})
        self.assertIn("SYS-PORTAL", {r["system_id"] for r in mapped.rows["systems"]})
        self.assertEqual(len(mapped.held), 1)
        self.assertIn("'Nothing Like It' is no technology service", mapped.held[0])

    def test_a_relation_with_a_qualifier_has_to_say_it(self) -> None:
        spec = self._apps(relations={"parts": "system_reads_writes"})
        with self.assertRaises(inventory.MappingError) as caught:
            inventory.parse_mapping(spec)
        self.assertIn("every system_reads_writes row has a operation", str(caught.exception))

    def test_a_relation_neither_end_of_which_is_the_record(self) -> None:
        with self.assertRaises(inventory.MappingError) as caught:
            inventory.parse_mapping(self._apps(relations={"parts": "interface_transports_data_asset"}))
        self.assertIn("neither end is a system", str(caught.exception))

    def test_each_name_makes_its_own_record(self) -> None:
        links = ("id,name,from,to\nI1,Orders,Portal;Ledger,Ledger\n")
        mapping = self._apps()
        mapping["systems"].pop("relations")
        mapping["interfaces"] = {"file": "links.csv", "code": "id", "id": {"prefix": "INT-", "from": "name"},
                                 "each": "from", "columns": {"name": "name", "from": "source_system_id",
                                                             "to": "target_system_id"},
                                 "defaults": {"status": "Active"}}
        mapped = self._apply(mapping, {"apps.csv": self.APPS, "parts.csv": self.PARTS, "links.csv": links})
        made = {r["interface_id"]: (r["name"], r["source_system_id"]) for r in mapped.rows["interfaces"]}
        self.assertEqual(made, {"INT-ORDERS-PORTAL": ("Orders (Portal)", "SYS-PORTAL"),
                                "INT-ORDERS-LEDGER": ("Orders (Ledger)", "SYS-LEDGER")})

    def test_each_needs_a_reference_and_an_id_rule(self) -> None:
        mapping = self._apps(each="name")
        with self.assertRaises(inventory.MappingError) as caught:
            inventory.parse_mapping(mapping)
        self.assertIn("read into one reference field", str(caught.exception))

    def test_a_display_name_resolves_by_its_last_part_only_where_said(self) -> None:
        apps = "id,name,parent,owner\nA1,Ledger,,ORG-IT\nA2,Ledger Exits,Core / Ledger,ORG-IT\n"
        spec = self._apps(columns={"name": "name", "owner": "owner_org_id", "parent": "extends_system_id"},
                          skip_rows=0)
        spec["systems"].pop("relations")
        held = self._apply(spec, {"apps.csv": apps, "parts.csv": self.PARTS}).held
        self.assertTrue(any("'Core / Ledger' is no system" in line for line in held), held)
        spec["systems"]["path_separator"] = " / "
        mapped = self._apply(spec, {"apps.csv": apps, "parts.csv": self.PARTS})
        exits = next(r for r in mapped.rows["systems"] if r["system_id"] == "SYS-LEDGER-EXITS")
        self.assertEqual(exits["extends_system_id"], "SYS-LEDGER")

    def test_a_date_in_a_quarter_field_is_its_quarter_and_said(self) -> None:
        apps = "id,name,owner,gone\nA1,Ledger,ORG-IT,2028-11-30\n"
        spec = self._apps(columns={"name": "name", "owner": "owner_org_id", "gone": "lifecycle_end_of_life"},
                          skip_rows=0)
        spec["systems"].pop("relations")
        mapped = self._apply(spec, {"apps.csv": apps, "parts.csv": self.PARTS})
        self.assertEqual(mapped.rows["systems"][0]["lifecycle_end_of_life"], "2028-Q4")
        self.assertNotIn("_from_day", mapped.rows["systems"][0])
        self.assertIn("dates read as the quarter they fall in: system lifecycle_end_of_life", mapped.skipped)

    def test_quarter_of(self) -> None:
        self.assertEqual(inventory.quarter_of("2027-07-01"), "2027-Q3")
        self.assertEqual(inventory.quarter_of("2027-12-31"), "2027-Q4")
        self.assertIsNone(inventory.quarter_of("2027-13-01"))
        self.assertIsNone(inventory.quarter_of("2027-Q3"))


class TestEachToolKeepsItsOwnKey(unittest.TestCase):
    """A ServiceNow sys_id in cmdb_ci_sys_id and any other tool's id under
    its own name. Every import once wrote any tool's id where the reconcile
    reads a sys_id, so a LeanIX fact sheet counted as a linked CI."""

    files = {"apps.csv": TestTheKeys.APPS, "parts.csv": TestTheKeys.PARTS}

    def _apply(self, mapping: dict, root: Path = None):
        source = Path(tempfile.mkdtemp(prefix="aac-own-key-"))
        self.addCleanup(remove_scratch, source, "aac-own-key-")
        for name, text in self.files.items():
            (source / name).write_text(text, encoding="utf-8")
        return inventory.apply(inventory.parse_mapping(mapping), source, model_module.load(root or _estate(self)))

    def _mapping(self, source):
        mapping = TestTheKeys._apps(self)
        if source is None:
            mapping.pop("source")
        else:
            mapping["source"] = source
        return mapping

    @staticmethod
    def _keys(mapped, kind, entity_id):
        pk = ENTITY_TYPES[kind].pk
        record = next(r for r in mapped.rows[kind] if r[pk] == entity_id)
        return record.get("source_key"), record.get("cmdb_ci_sys_id")

    def test_a_code_with_no_tool_named_is_refused(self) -> None:
        with self.assertRaises(inventory.MappingError) as caught:
            inventory.parse_mapping(self._mapping(None))
        said = str(caught.exception)
        self.assertIn("systems and tech_services name a code column and not the tool the codes are from", said)
        self.assertIn("`source: ServiceNow`", said)

    def test_another_tools_id_is_kept_under_its_name(self) -> None:
        mapped = self._apply(self._mapping("LeanIX"))
        self.assertEqual(self._keys(mapped, "systems", "SYS-LEDGER"), ("leanix:A1", None))
        self.assertEqual(self._keys(mapped, "tech_services", "TS-DATABASE"), ("leanix:T1", None))

    def test_a_servicenow_id_is_the_sys_id(self) -> None:
        mapped = self._apply(self._mapping("ServiceNow"))
        self.assertEqual(self._keys(mapped, "systems", "SYS-LEDGER"), (None, "A1"))
        self.assertEqual(self._keys(mapped, "tech_services", "TS-DATABASE"), (None, "T1"))

    def test_a_renamed_record_is_found_by_its_own_tools_key_and_no_other(self) -> None:
        root = _estate(self)
        folder = root / "10_MODEL" / "systems"
        folder.mkdir(parents=True)
        (folder / "SYS-OLD-LEDGER.yaml").write_text(
            "system_id: SYS-OLD-LEDGER\nname: Old Ledger\nstatus: Active\nowner_org_id: ORG-IT\n"
            "criticality: Low\nsource_key: leanix:A1\n", encoding="utf-8")
        again = self._apply(self._mapping("LeanIX"), root)
        self.assertNotIn("SYS-LEDGER", {r["system_id"] for r in again.rows["systems"]})
        self.assertTrue(any("A1 is already SYS-OLD-LEDGER" in line for line in again.conflicts), again.conflicts)
        # The same code from another tool is another tool's record.
        other = self._apply(self._mapping("Portfolio"), root)
        self.assertIn("SYS-LEDGER", {r["system_id"] for r in other.rows["systems"]})

    def test_a_later_export_brings_in_a_new_consumer_of_an_interface(self) -> None:
        """An interface read with `each` is a record per consumer, every one
        with the row's code: a later export's new consumer was once taken for
        its siblings' record, and neither it nor its relation rows came in."""
        root = _estate(self)
        model_dir = root / "10_MODEL"
        (model_dir / "systems").mkdir(parents=True)
        for system_id, name, code in (("SYS-LEDGER", "Ledger", "A1"), ("SYS-PORTAL", "Portal", "A2")):
            (model_dir / "systems" / ("%s.yaml" % system_id)).write_text(
                "system_id: %s\nname: %s\nstatus: Active\nowner_org_id: ORG-IT\ncriticality: Low\n"
                "source_key: leanix:%s\n" % (system_id, name, code), encoding="utf-8")
        (model_dir / "interfaces").mkdir()
        for consumer in ("Portal", "Ledger"):
            (model_dir / "interfaces" / ("INT-ORDERS-%s.yaml" % consumer.upper())).write_text(
                "interface_id: INT-ORDERS-%s\nname: Orders (%s)\nstatus: Active\nsource_system_id: SYS-%s\n"
                "target_system_id: SYS-LEDGER\nsource_key: leanix:I1\n" % (consumer.upper(), consumer, consumer.upper()),
                encoding="utf-8")
        self.files = {"apps.csv": TestTheKeys.APPS + "A3,Billing,Runtime,ORG-IT\n", "parts.csv": TestTheKeys.PARTS,
                      "links.csv": "id,name,from,to\nI1,Orders,Portal;Ledger;Billing,Ledger\n"}
        mapping = self._mapping("LeanIX")
        mapping["systems"].pop("relations")
        mapping["interfaces"] = {"file": "links.csv", "code": "id", "id": {"prefix": "INT-", "from": "name"},
                                 "each": "from", "columns": {"name": "name", "from": "source_system_id",
                                                             "to": "target_system_id"},
                                 "defaults": {"status": "Active"}}
        later = self._apply(mapping, root)
        self.assertIn("INT-ORDERS-BILLING", {r["interface_id"] for r in later.rows["interfaces"]})
        self.assertFalse([line for line in later.conflicts if "I1 is already" in line], later.conflicts)

    def test_a_consumer_that_replaces_another_is_made_and_not_taken_for_it(self) -> None:
        """The fact sheet's code names every consumer's record, so a later
        export that drops Web and adds Billing once held Billing back as the
        dropped Web's record."""
        root = _estate(self)
        model_dir = root / "10_MODEL"
        (model_dir / "systems").mkdir(parents=True)
        for system_id, name, code in (("SYS-LEDGER", "Ledger", "A1"), ("SYS-PORTAL", "Portal", "A2"),
                                      ("SYS-WEB", "Web", "A4")):
            (model_dir / "systems" / ("%s.yaml" % system_id)).write_text(
                "system_id: %s\nname: %s\nstatus: Active\nowner_org_id: ORG-IT\ncriticality: Low\n"
                "source_key: leanix:%s\n" % (system_id, name, code), encoding="utf-8")
        (model_dir / "interfaces").mkdir()
        for consumer in ("Portal", "Web"):
            (model_dir / "interfaces" / ("INT-ORDERS-%s.yaml" % consumer.upper())).write_text(
                "interface_id: INT-ORDERS-%s\nname: Orders (%s)\nstatus: Active\nsource_system_id: SYS-%s\n"
                "target_system_id: SYS-LEDGER\nsource_key: leanix:I1\n" % (consumer.upper(), consumer, consumer.upper()),
                encoding="utf-8")
        self.files = {"apps.csv": TestTheKeys.APPS + "A3,Billing,Runtime,ORG-IT\n", "parts.csv": TestTheKeys.PARTS,
                      "links.csv": "id,name,from,to\nI1,Orders,Portal;Billing,Ledger\n"}
        mapping = self._mapping("LeanIX")
        mapping["systems"].pop("relations")
        mapping["interfaces"] = {"file": "links.csv", "code": "id", "id": {"prefix": "INT-", "from": "name"},
                                 "each": "from", "columns": {"name": "name", "from": "source_system_id",
                                                             "to": "target_system_id"},
                                 "defaults": {"status": "Active"}}
        later = self._apply(mapping, root)
        self.assertIn("INT-ORDERS-BILLING", {r["interface_id"] for r in later.rows["interfaces"]})
        self.assertFalse([line for line in later.conflicts if "I1 is already" in line], later.conflicts)

    def test_a_record_imported_before_source_key_is_found_by_its_old_place(self) -> None:
        """Until 2026-11-25 an import kept the tool's id in cmdb_ci_sys_id: a
        record renamed in the tool since is found there, not made twice."""
        root = _estate(self)
        (root / "10_MODEL" / "systems").mkdir(parents=True)
        (root / "10_MODEL" / "systems" / "SYS-OLD-LEDGER.yaml").write_text(
            "system_id: SYS-OLD-LEDGER\nname: Old Ledger\nstatus: Active\nowner_org_id: ORG-IT\n"
            "criticality: Low\ncmdb_ci_sys_id: A1\n", encoding="utf-8")
        later = self._apply(self._mapping("LeanIX"), root)
        self.assertNotIn("SYS-LEDGER", {r["system_id"] for r in later.rows["systems"]})
        self.assertTrue(any("A1 is already SYS-OLD-LEDGER" in line for line in later.conflicts), later.conflicts)

    def test_a_reference_by_an_earlier_imports_code_resolves(self) -> None:
        """An integration list naming its systems by the portfolio's ids finds
        them, as the Sources page's Words step says it does: before
        `source_key` the code sat in cmdb_ci_sys_id, which every import read."""
        root = _estate(self)
        (root / "10_MODEL" / "systems").mkdir(parents=True)
        for system_id, code in (("SYS-POLICY", "APP001"), ("SYS-RATING", "APP004")):
            (root / "10_MODEL" / "systems" / ("%s.yaml" % system_id)).write_text(
                "system_id: %s\nname: %s\nstatus: Active\nowner_org_id: ORG-IT\ncriticality: Low\n"
                "source_key: portfolio:%s\n" % (system_id, system_id[4:].title(), code), encoding="utf-8")
        self.files = {"links.csv": "Interface,From,To\nRating request,APP001,APP004\n"}
        mapping = {"interfaces": {"file": "links.csv", "id": {"prefix": "INT-", "from": "name"},
                                  "columns": {"Interface": "name", "From": "source_system_id",
                                              "To": "target_system_id"},
                                  "defaults": {"status": "Active"}}}
        mapped = self._apply(mapping, root)
        self.assertEqual(mapped.held, [])
        self.assertEqual([(r["source_system_id"], r["target_system_id"]) for r in mapped.rows["interfaces"]],
                         [("SYS-POLICY", "SYS-RATING")])


if __name__ == "__main__":
    unittest.main()
