"""Tests for the estate written as ServiceNow's CSDM, `terrane export csdm`.

Files out, never a write in: a CSV per CSDM table and one of CI
relationships, for an import set. Which table, column and relationship type
each thing becomes is data, `60_SOURCES/servicenow/csdm.yaml`. These hold
the export to it: a file per table the mapping names with a row per record,
every row's correlation id the record's Terrane id and no two alike, every
relationship's two ends rows of their files, the same bytes twice, a
mapping that is wrong refused whole with every problem named, and the
files read back into the reconcile matching every record on its id.
"""

from __future__ import annotations

import csv
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import cli, cmdb, csdm  # noqa: E402
from terrane.schema import ENTITY_TYPES  # noqa: E402

from _fixture import REPO, remove_scratch, seeded_model, setup_shared, teardown_shared  # noqa: E402


def setUpModule() -> None:
    setup_shared()


def tearDownModule() -> None:
    teardown_shared()


def _rows(text: str):
    return list(csv.DictReader(io.StringIO(text)))


def _tagged(record: dict, tag: str) -> bool:
    tags = record.get("tags") or []
    return tag in (tags if isinstance(tags, list) else [t.strip() for t in str(tags).split(";")])


class TestTheShippedMapping(unittest.TestCase):
    def setUp(self) -> None:
        self.mapping = csdm.load_mapping(REPO / csdm.MAPPING)

    def test_it_maps_the_kinds_the_plan_names(self) -> None:
        kinds = {t.kind for t in self.mapping.tables}
        self.assertEqual(kinds, {"capabilities", "systems", "business_objects", "tech_services", "org_units"})
        self.assertEqual(self.mapping.csdm, "5")

    def test_the_reconcile_reads_the_classes_the_export_writes(self) -> None:
        """A CI loaded from the export comes back in a later export with the
        class it was written as, and is reconciled as the kind it came from."""
        for table in self.mapping.tables:
            if table.per or table.group or table.kind == "org_units":
                continue
            with self.subTest(table=table.key):
                ci = {"sys_class_name": table.table, "service_classification": "Technical Service"}
                self.assertEqual(cmdb.kind_of(ci).type_name, table.kind)

    def test_the_repository_is_the_shipped_copy(self) -> None:
        self.assertEqual(csdm.mapping_path(REPO), REPO / csdm.MAPPING)

    def test_products_are_said_to_be_left_out(self) -> None:
        self.assertTrue(any(line.startswith("Products:") for line in self.mapping.unmapped), self.mapping.unmapped)


class TestTheExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.model = seeded_model()
        cls.mapping = csdm.load_mapping(REPO / csdm.MAPPING)
        cls.result = csdm.build(cls.model, cls.mapping)
        cls.files = dict(cls.result.files)
        cls.tables = {t.key: t for t in cls.mapping.tables}

    def _file(self, key: str):
        return _rows(self.files[self.tables[key].file])

    def test_a_file_per_table_and_a_row_per_record(self) -> None:
        for table in self.mapping.tables:
            if table.per or table.group:
                continue
            with self.subTest(table=table.key):
                pk = ENTITY_TYPES[table.kind].pk
                wanted = [str(r[pk]) for r in self.model.all_of(table.kind)
                          if not (table.except_tag and _tagged(r, table.except_tag))]
                self.assertEqual(sorted(r["correlation_id"] for r in self._file(table.key)), sorted(wanted))

    def test_no_two_rows_share_a_correlation_id(self) -> None:
        seen = {}
        for table in self.mapping.tables:
            for row in self._file(table.key):
                self.assertNotIn(row["correlation_id"], seen, (table.key, seen.get(row["correlation_id"])))
                seen[row["correlation_id"]] = table.key

    def test_an_application_service_per_system_that_names_its_environment(self) -> None:
        systems = [s for s in self.model.all_of("systems") if s.get("environment")]
        rows = self._file("application_services")
        self.assertEqual(len(rows), len(systems))
        first = rows[0]
        system_id, _, place = first["correlation_id"].partition("@")
        system = self.model.get("systems", system_id)
        self.assertEqual(place, str(system["environment"]))
        self.assertEqual(first["name"], "%s (%s)" % (system["name"], system["environment"]))
        left = len(self.model.all_of("systems")) - len(systems)
        if left:
            self.assertIn("%d systems name no environment, so have no application service." % left,
                          self.result.notes)

    def test_an_offering_names_the_service_of_its_category(self) -> None:
        services = {r["correlation_id"]: r["name"] for r in self._file("technology_management_services")}
        offered = [t for t in self.model.all_of("tech_services") if not _tagged(t, "network-fabric")]
        self.assertEqual(sorted(services.values()),
                         sorted({"%s services" % t["service_category"] for t in offered}))
        for row in self._file("technology_service_offerings"):
            record = self.model.get("tech_services", row["correlation_id"])
            self.assertEqual(services[row["parent"]], "%s services" % record["service_category"])
            self.assertEqual(row["service_classification"], "Technical Service")

    def test_every_relationship_joins_two_rows_of_their_files(self) -> None:
        ids = {}
        for table in self.mapping.tables:
            ids.setdefault(table.table, set()).update(r["correlation_id"] for r in self._file(table.key))
        rels = _rows(self.files[csdm.REL_FILE])
        self.assertTrue(rels)
        for row in rels:
            self.assertIn(row["parent"], ids[row["parent_class"]], row)
            self.assertIn(row["child"], ids[row["child_class"]], row)
            self.assertRegex(row["type"], r"^[^:]+::[^:]+$")
        self.assertEqual(len(rels), len({(r["parent"], r["type"], r["child"]) for r in rels}), "no row twice")

    def test_a_system_uses_the_objects_its_stores_hold(self) -> None:
        held = {}
        for row in self.model.relation_rows("data_asset_holds_business_object"):
            held.setdefault(row["data_asset_id"], set()).add(row["business_object_id"])
        pair = next((r["system_id"], obj) for r in self.model.relation_rows("system_reads_writes")
                    for obj in sorted(held.get(r["data_asset_id"], ())))
        uses = {(r["parent"], r["child"]) for r in _rows(self.files[csdm.REL_FILE]) if r["type"] == "Uses::Used by"}
        self.assertIn(pair, uses)

    def test_an_offering_contains_the_application_services_that_use_it(self) -> None:
        row = next(r for r in self.model.relation_rows("system_uses_tech_service")
                   if (self.model.get("systems", r["system_id"]) or {}).get("environment")
                   and not _tagged(self.model.get("tech_services", r["tech_service_id"]), "network-fabric"))
        system = self.model.get("systems", row["system_id"])
        service = "%s@%s" % (row["system_id"], str(system["environment"]))
        typed = {(r["parent"], r["type"], r["child"]) for r in _rows(self.files[csdm.REL_FILE])}
        self.assertIn((row["tech_service_id"], "Contains::Contained by", service), typed)
        self.assertIn((row["system_id"], "Consumes::Consumed by", service), typed)

    def test_no_model_word_reaches_a_column_with_a_value_table(self) -> None:
        for table in self.mapping.tables:
            rows = self._file(table.key)
            for column in table.columns:
                if not column.values:
                    continue
                with self.subTest(table=table.key, column=column.name):
                    allowed = set(column.values.values()) | {""}
                    self.assertTrue({r[column.name] for r in rows} <= allowed)

    def test_the_same_estate_is_the_same_bytes(self) -> None:
        again = csdm.build(self.model, self.mapping)
        self.assertEqual(again.files, self.result.files)
        for name, text in self.result.files:
            self.assertNotIn("\r", text, name)

    def test_the_readme_counts_what_it_wrote(self) -> None:
        readme = self.files["README.md"]
        for table in self.mapping.tables:
            self.assertIn("| `%s` | %s, `%s` | %d | `%s` |" % (table.file, table.label, table.table,
                                                              self.result.counts[table.key], table.coalesce), readme)
        self.assertIn("coalescing on `correlation_id`", readme)

    def test_the_readme_gives_the_load_order_and_the_columns_holding_ids(self) -> None:
        readme = self.files["README.md"]
        order = readme.split("Load them in this order", 1)[1].split("\n", 1)[0]
        files = [t.file for t in self.mapping.tables]
        placed = [order.index("`%s`" % f) for f in files]
        self.assertLess(order.index("`sys_user_group.csv`"), order.index("`cmdb_ci_business_app.csv`"))
        self.assertLess(order.index("`technology_management_services.csv`"),
                        order.index("`technology_service_offerings.csv`"))
        self.assertEqual(len(placed), len(set(placed)), "every file once")
        self.assertIn("`parent` in `cmdb_ci_business_capability.csv`, `parent` in `technology_service_offerings.csv`",
                      readme)
        self.assertIn("| `cmdb_rel_ci.csv` | CI relationships, `cmdb_rel_ci` | %d | `parent`, `type` and `child` |"
                      % self.result.counts["relationships"], readme)

    def test_the_committed_folder_holds_what_the_mapping_writes_and_no_more(self) -> None:
        """A file the mapping stopped writing would sit in the committed
        folder unchanged, which the generated-output check cannot see."""
        folder = REPO / "70_ARTIFACTS" / "export" / "csdm"
        self.assertEqual(sorted(p.name for p in folder.iterdir()), sorted(name for name, _ in self.result.files))

    def test_the_readme_says_how_to_load_the_groups(self) -> None:
        """A group is not a CI, and the other files name the groups: they
        coalesce on their name and load first, and a group's parent, a row
        of the same file, takes a second run, as a capability's does."""
        readme = self.files["README.md"]
        self.assertIn("| `sys_user_group.csv` | Group, `sys_user_group` |", readme)
        self.assertIn("| `name` |", readme)
        self.assertIn("Load them in this order, each after the files its references name: `sys_user_group.csv`,",
                      readme)
        self.assertIn("`parent` in `sys_user_group.csv`, `parent` in `cmdb_ci_business_capability.csv`", readme)

    def test_read_back_every_record_matches_on_its_id(self) -> None:
        """The plan's check: the files loaded into ServiceNow and exported
        again come back to the reconcile as correlation id matches, every
        one, and nothing is left on either side."""
        cis = []
        for table in self.mapping.tables:
            if table.per or table.group or table.kind == "org_units":
                continue
            for number, row in enumerate(self._file(table.key)):
                record = self.model.get(table.kind, row["correlation_id"]) or {}
                cis.append(dict(row, sys_class_name=table.table,
                                sys_id=record.get("cmdb_ci_sys_id") or "%s-%04d" % (table.key, number)))
        result = cmdb.reconcile(self.model, cis)
        matched = [r for r in result.rows if r.category not in ("ATTR_MISMATCH", "MODEL_ONLY")]
        self.assertEqual({r.confidence for r in matched}, {"correlation-id"})
        self.assertNotIn("CMDB_ONLY", result.counts)
        left = {r.record_id for r in result.rows if r.category == "MODEL_ONLY"}
        fabric = {t["tech_service_id"] for t in self.model.all_of("tech_services") if _tagged(t, "network-fabric")}
        self.assertEqual(left, fabric, "only what the export leaves out on purpose")


class TestTheWorkedOutRows(unittest.TestCase):
    """Ids one per value, the same bytes whatever the order of a set, and a
    group's own column filled."""

    def _build(self, categories, columns=None):
        from terrane.model import Model

        model = Model(Path(tempfile.gettempdir()))
        for number, category in enumerate(categories):
            model.entities.setdefault("tech_services", {})["TS-%d" % number] = {
                "_type": "tech_services", "tech_service_id": "TS-%d" % number, "name": "Service %d" % number,
                "status": "Active", "service_category": category}
        mapping = csdm.parse_mapping({"csdm": "5", "tables": {
            "services": {"from": "tech_services", "group": "service_category", "name": "{value} services",
                         "table": "cmdb_ci_service_technical",
                         "columns": columns or {"name": "name", "u_category": "service_category"}},
            "offerings": {"from": "tech_services", "table": "service_offering",
                          "columns": {"name": "name", "parent": {"group": "services"}}},
        }})
        return csdm.build(model, mapping)

    def test_two_words_alike_but_for_case_or_script_are_two_ids(self) -> None:
        result = self._build(["Data", "data", "AI/ML", "AI-ML", "アプリ", "データ"])
        rows = _rows(dict(result.files)["services.csv"])
        ids = [r["correlation_id"] for r in rows]
        self.assertEqual(len(ids), 6)
        self.assertEqual(len(set(ids)), 6, ids)
        self.assertIn("service_category@AI%2FML", ids)
        # A group's own column is the value it was made from, not empty.
        self.assertEqual({r["u_category"] for r in rows}, {"Data", "data", "AI/ML", "AI-ML", "アプリ", "データ"})
        offerings = {r["correlation_id"]: r["parent"] for r in _rows(dict(result.files)["offerings.csv"])}
        self.assertEqual(len(set(offerings.values())), 6, "each offering names its own category's service")

    def test_the_same_values_in_another_order_are_the_same_bytes(self) -> None:
        one = self._build(["Network", "Data", "AI"])
        two = self._build(["AI", "Network", "Data"])
        self.assertEqual(dict(one.files)["services.csv"], dict(two.files)["services.csv"])


class TestAnEarlierRunsFiles(unittest.TestCase):
    def test_only_a_file_this_export_wrote_before_goes(self) -> None:
        out = Path(tempfile.mkdtemp(prefix="aac-csdm-stale-"))
        self.addCleanup(remove_scratch, out, "aac-csdm-stale-")
        estate = Path(tempfile.mkdtemp(prefix="aac-csdm-estate-"))
        self.addCleanup(remove_scratch, estate, "aac-csdm-estate-")
        model = seeded_model()
        csdm.export_csdm(model, REPO, out)
        self.assertTrue((out / "sys_user_group.csv").is_file())
        (out / "my_notes.csv").write_text("mine\n", encoding="utf-8")
        # The estate's own mapping, without the groups.
        own = (REPO / csdm.MAPPING).read_text(encoding="utf-8")
        start = own.index("  # The teams, as the groups")
        own = own[:start] + own[own.index("  capabilities:\n"):]
        (estate / csdm.MAPPING).parent.mkdir(parents=True)
        (estate / csdm.MAPPING).write_text(own, encoding="utf-8")
        csdm.export_csdm(model, estate, out)
        self.assertFalse((out / "sys_user_group.csv").exists(), "the earlier run's own file goes")
        self.assertTrue((out / "my_notes.csv").is_file(), "a person's own file stays")


class TestAMappingThatCannotBeApplied(unittest.TestCase):
    def test_every_problem_is_named_at_once(self) -> None:
        bad = {
            "csdm": "5",
            "tables": {
                "systems": {"table": "cmdb_ci_business_app", "label": "Business Application", "columns": {
                    "name": "name",
                    "managed_by_group": "owner_org_id",
                    "business_criticality": {"field": "criticality", "values": {"High": "1 - most critical"}},
                    "u_shade": "shade",
                }},
                "widgets": {"table": "u_widget"},
                "services": {"from": "tech_services", "group": "service_category", "table": "cmdb_ci_service_technical",
                             "name": "Services"},
            },
            "relationships": [
                {"relation": "system_realizes_capability", "type": "Provided by", "parent": "capabilities",
                 "child": "systems"},
            ],
        }
        with self.assertRaises(csdm.CsdmError) as caught:
            csdm.parse_mapping(bad)
        said = str(caught.exception)
        self.assertIn("owner_org_id is a reference; say by: correlation_id or by: name", said)
        self.assertIn("no CSDM value for Medium, Low", said)
        self.assertIn("shade is not a field of a system", said)
        self.assertIn("widgets is not a kind of record the model holds", said)
        self.assertIn("a group's rows need a name with {value} in it", said)
        self.assertIn("type 'Provided by' is not ServiceNow's `Parent::Child` words", said)
        self.assertIn("capabilities is not one of the tables above", said)

    def test_a_mistake_in_the_shape_is_named_with_the_rest(self) -> None:
        """Each was once a traceback, a file written over another, an enum
        word sent out unmapped, or a problem found one at a time in build."""
        bad = {
            "csdm": "5",
            "tables": {
                "systems": {"table": "cmdb_ci_business_app", "columns": {
                    "name": "name",
                    "business_criticality": "criticality",
                    "install_type": {"field": "hosting", "values": ["On Premise", "Cloud"]},
                }},
                "apps_again": {"from": "systems", "table": "cmdb_ci_business_app", "columns": ["name"]},
                "capabilities": {"table": "cmdb_ci_business_capability", "columns": {"name": "name"}},
                "readme": {"from": "capabilities", "table": "README.md", "columns": {"name": "name"}},
            },
            "relationships": [
                {"relation": "system_uses_tech_service", "type": "Depends on::Used by", "parent": "systems",
                 "child": "capabilities"},
            ],
        }
        with self.assertRaises(csdm.CsdmError) as caught:
            csdm.parse_mapping(bad)
        said = str(caught.exception)
        self.assertIn("criticality has a fixed list (High, Medium, Low); say its values, every one of them", said)
        self.assertIn("values are `model word: CSDM word` lines", said)
        self.assertIn("tables apps_again columns: expected `CSDM column: field` lines", said)
        self.assertIn("tables systems and apps_again all write cmdb_ci_business_app.csv", said)
        self.assertIn("relationships system_uses_tech_service: joins systems to tech_services, not systems to "
                      "capabilities", said)
        with self.assertRaises(csdm.CsdmError) as listed:
            csdm.parse_mapping({"csdm": "5", "tables": ["systems"]})
        self.assertIn("tables: expected a table per key", str(listed.exception))

    def test_each_relationship_joins_the_ends_it_can(self) -> None:
        tables = {
            "systems": {"table": "cmdb_ci_business_app", "columns": {"name": "name"}},
            "services": {"from": "systems", "per": "environment", "table": "cmdb_ci_service_discovered",
                         "columns": {"name": "name"}},
            "capabilities": {"table": "cmdb_ci_business_capability", "columns": {"name": "name"}},
            "offerings": {"from": "tech_services", "table": "service_offering", "columns": {"name": "name"}},
        }
        bad = {"csdm": "5", "tables": tables, "unmapped": "Products are left out", "relationships": [
            {"relation": "system_consumes_application_service", "type": "Consumes::Consumed by",
             "parent": "systems", "child": "capabilities"},
            {"relation": "system_realizes_capability", "type": "Provided by::Provides", "parent": "capabilities",
             "child": "services"},
            {"relation": "tech_service_connects_to", "type": "Depends on::Used by", "parent": "offerings",
             "child": "offerings"},
        ]}
        with self.assertRaises(csdm.CsdmError) as caught:
            csdm.parse_mapping(bad)
        said = str(caught.exception)
        self.assertIn("system_consumes_application_service: joins systems (records) to systems (made per system)",
                      said)
        self.assertIn("system_realizes_capability: joins records, and services is made per value", said)
        self.assertIn("tech_service_connects_to: joins a technology service to another", said)
        self.assertIn("unmapped: expected a list of sentences", said)
        with self.assertRaises(csdm.CsdmError) as blank:
            csdm.parse_mapping({"csdm": "5", "tables": {"systems": {"table": "cmdb_ci_business_app", "columns": {
                "business_criticality": {"field": "criticality",
                                         "values": {"High": "1 - most critical", "Medium": None, "Low": ""}}}}},
                "relationships": {"relation": "x"}})
        said = str(blank.exception)
        self.assertIn("no CSDM value for Medium, Low", said)
        self.assertIn("relationships: expected a list", said)


class TestATableNamedOutOfTheFolder(unittest.TestCase):
    """A table's file is a file of the export's own folder.

    The export wrote `<table>.csv`, or `<key>.csv`, into the folder it was
    given, whatever the mapping called the table: `table: ../../escaped`
    in an estate's `csdm.yaml` wrote a CSV two folders up."""

    def _estate(self, old: str, new: str) -> Path:
        estate = Path(tempfile.mkdtemp(prefix="aac-csdm-estate-"))
        self.addCleanup(remove_scratch, estate, "aac-csdm-estate-")
        own = (REPO / csdm.MAPPING).read_text(encoding="utf-8")
        self.assertEqual(own.count(old), 1, old)
        (estate / csdm.MAPPING).parent.mkdir(parents=True)
        (estate / csdm.MAPPING).write_text(own.replace(old, new), encoding="utf-8")
        return estate

    def _refused(self, old: str, new: str, value: str) -> None:
        from contextlib import nullcontext
        from unittest import mock

        from terrane import loader

        estate = self._estate(old, new)
        # Two folders down, so `../..` lands in a folder this test made.
        out = estate / "out" / "csdm"
        before = sorted(p.relative_to(estate).as_posix() for p in estate.rglob("*"))
        readers = [("bundled", mock.patch.object(loader, "_pyyaml", None))]
        if loader._pyyaml is not None:
            readers.insert(0, ("PyYAML", nullcontext()))
        for name, reader in readers:
            with self.subTest(reader=name, value=value), reader:
                with self.assertRaises(csdm.CsdmError) as caught:
                    csdm.export_csdm(seeded_model(), estate, out)
                said = str(caught.exception)
                self.assertIn("csdm.yaml", said)
                self.assertIn(repr(value), said)
                self.assertIn("a table's file sits in the export's own folder", said)
        self.assertEqual(sorted(p.relative_to(estate).as_posix() for p in estate.rglob("*")), before,
                         "nothing was written, in the folder or out of it")

    def test_a_table_two_folders_up(self) -> None:
        self._refused("    table: sys_user_group\n", "    table: ../../escaped\n", "../../escaped")

    def test_a_table_behind_a_space(self) -> None:
        self._refused("    table: sys_user_group\n", "    table: ' ../../escaped'\n", " ../../escaped")

    def test_a_table_with_a_backslash(self) -> None:
        self._refused("    table: sys_user_group\n", "    table: '..\\..\\escaped'\n", "..\\..\\escaped")

    def test_a_table_on_a_drive(self) -> None:
        self._refused("    table: sys_user_group\n", "    table: 'C:escaped'\n", "C:escaped")

    def test_a_table_from_the_root(self) -> None:
        self._refused("    table: sys_user_group\n", "    table: /tmp/escaped\n", "/tmp/escaped")

    def test_a_key_that_names_its_own_file(self) -> None:
        # A table with `per` or `group` is written under its key.
        self._refused("  application_services:\n", "  '../../escaped':\n", "../../escaped")

    def test_a_mapping_made_in_code_is_held_when_written(self) -> None:
        """`build` takes a mapping from more than `load_mapping`, and the
        folder may hold a link: the check is where the file is written too."""
        estate = self._estate("    table: sys_user_group\n", "    table: sys_user_group\n")
        mapping = csdm.load_mapping(estate / csdm.MAPPING)
        tables = tuple(t._replace(table="../../escaped") if t.key == "org_units" else t for t in mapping.tables)
        out = estate / "out" / "csdm"
        with mock_load(mapping._replace(tables=tables)):
            with self.assertRaises(csdm.CsdmError):
                csdm.export_csdm(seeded_model(), estate, out)
        self.assertFalse((estate / "escaped.csv").exists())


def mock_load(mapping):
    from unittest import mock

    return mock.patch.object(csdm, "load_mapping", lambda _path: mapping)


class TestTheCommand(unittest.TestCase):
    def test_it_writes_the_files_and_an_estates_own_mapping_wins(self) -> None:
        out = Path(tempfile.mkdtemp(prefix="aac-csdm-"))
        self.addCleanup(remove_scratch, out, "aac-csdm-")
        with redirect_stdout(io.StringIO()) as said:
            code = cli.main(["export", "csdm", "--out", str(out)])
        self.assertEqual(code, 0, said.getvalue())
        written = sorted(p.name for p in (out / "csdm").iterdir())
        self.assertIn(csdm.REL_FILE, written)
        self.assertIn("README.md", written)
        # An estate with a mapping of its own is read by its own.
        own = Path(tempfile.mkdtemp(prefix="aac-csdm-own-"))
        self.addCleanup(remove_scratch, own, "aac-csdm-own-")
        (own / csdm.MAPPING).parent.mkdir(parents=True)
        (own / csdm.MAPPING).write_text("csdm: '5'\ntables: {}\n", encoding="utf-8")
        self.assertEqual(csdm.mapping_path(own), own / csdm.MAPPING)
        self.assertEqual(csdm.mapping_path(out), REPO / csdm.MAPPING, "none of its own: the shipped one")


if __name__ == "__main__":
    unittest.main()
