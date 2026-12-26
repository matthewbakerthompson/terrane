"""The Backstage source: settings, the field owners and a catalog read from a file."""

from __future__ import annotations

import copy
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import traceback
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fixture import REPO, Sandbox, remove_scratch, seeded_model, seeded_root, teardown_shared  # noqa: E402

from terrane import backstage, cli, exports  # noqa: E402
from terrane.cmdb import FUZZY_THRESHOLD  # noqa: E402
from terrane.loader import parse_data_text  # noqa: E402
from terrane.match import Matcher, normalize  # noqa: E402
from terrane.query import load_views  # noqa: E402

PREFIX = "aac-test-"


def tearDownModule():  # noqa: N802
    teardown_shared()


class TestSettingsAndTheCatalogFile(unittest.TestCase):
    def setUp(self):
        # A folder of its own: nothing here needs a copy of the repository.
        self.scratch = Path(tempfile.mkdtemp(prefix=PREFIX))
        self.addCleanup(remove_scratch, self.scratch, PREFIX)

    def _file(self, text: str, name: str = "catalog.json") -> Path:
        path = self.scratch / name
        path.write_text(text, encoding="utf-8")
        return path

    def _folder(self, source_yaml: str) -> Path:
        """A settings folder holding only this `source.yaml`."""
        (self.scratch / "source.yaml").write_text(source_yaml, encoding="utf-8")
        return self.scratch

    def test_a_status_no_record_has_is_refused(self):
        folder = self._folder("tool: backstage\nlifecycles:\n  production: Live\n")
        with self.assertRaises(backstage.SettingsError) as caught:
            backstage.load_settings(folder)
        self.assertIn("Live", str(caught.exception))
        self.assertIn("Proposed, Planned, Active, Deprecated, Retired", str(caught.exception))

    def test_a_kind_the_export_does_not_write_is_refused(self):
        folder = self._folder("tool: backstage\npublish: [System, Component]\n")
        with self.assertRaises(backstage.SettingsError) as caught:
            backstage.load_settings(folder)
        self.assertIn("Component", str(caught.exception))

    def test_an_owner_word_that_is_neither_side_is_refused(self):
        path = self._file("systems:\n  owner_org_id: backstge\n", "field_sot.yaml")
        with self.assertRaises(backstage.SettingsError) as caught:
            backstage.load_field_sot(path)
        self.assertIn("backstge", str(caught.exception))
        self.assertIn("model or backstage", str(caught.exception))

    def test_missing_source_folder_gives_the_defaults(self):
        s = backstage.load_settings(self.scratch / "nowhere")
        self.assertEqual(s.namespace, "default")
        self.assertEqual(s.lifecycles["production"], "Active")
        self.assertEqual(s.lifecycles["retired"], "Retired")
        self.assertEqual(s.publish, ("Group", "Domain", "System", "API"))
        self.assertEqual(s.app_url, "")

    def test_a_lifecycles_block_replaces_the_default_map_whole(self):
        (self.scratch / "source.yaml").write_text("lifecycles:\n  Live: Active\n", encoding="utf-8")
        s = backstage.load_settings(self.scratch)
        self.assertEqual(s.lifecycles, {"live": "Active"})

    def test_the_shipped_settings_load(self):
        s = backstage.load_settings(REPO / "60_SOURCES" / "backstage")
        self.assertEqual(s.publish, ("Group", "Domain", "System", "API"))
        sot = backstage.load_field_sot(REPO / "60_SOURCES" / "backstage" / "field_sot.yaml")
        self.assertEqual(sot["systems"]["owner_org_id"], "model")
        # Every field the reconciliation compares, and none a record lacks.
        self.assertEqual(sot["systems"]["product"], "model")
        self.assertNotIn("owner_org_id", sot["org_units"])

    def test_a_missing_field_file_gives_nothing(self):
        self.assertEqual(backstage.load_field_sot(self.scratch / "none.yaml"), {})

    def test_entity_ref_is_lower_case_with_a_default_namespace(self):
        e = {"kind": "System", "metadata": {"name": "SYS-Ledger"}}
        self.assertEqual(backstage.entity_ref(e), "system:default/sys-ledger")

    def test_an_object_with_items_is_read_as_its_list(self):
        path = self._file(json.dumps({"items": [{"kind": "System", "metadata": {"name": "a"}}]}))
        self.assertEqual(len(backstage.read_catalog_file(path).entities), 1)

    def test_an_empty_list_is_an_empty_catalog(self):
        c = backstage.read_catalog_file(self._file("[]"))
        self.assertEqual((c.entities, c.skipped), ([], 0))

    def test_a_file_that_is_no_catalog_says_so(self):
        # Named by what each holds, so the YAML cases reach the YAML reader and
        # the empty ones reach the "no list of entities" branch (data is None).
        cases = (
            ("empty.yaml", ""),
            ("comments.yaml", "# nothing here\n"),
            ("entity.yaml", "kind: System\n"),
            ("entity.json", '{"kind": "System"}'),
            ("numbers.json", "[1, 2]"),
        )
        for name, text in cases:
            with self.subTest(name=name):
                with self.assertRaises(backstage.CatalogError):
                    backstage.read_catalog_file(self._file(text, name))

    def test_a_binary_file_says_so_in_a_sentence(self):
        path = self.scratch / "binary.json"
        path.write_bytes(b"\xff\xfe\x00")
        with self.assertRaises(backstage.CatalogError) as ctx:
            backstage.read_catalog_file(path)
        self.assertIn("binary.json", str(ctx.exception))

    def test_a_missing_file_says_so(self):
        with self.assertRaises(backstage.CatalogError) as ctx:
            backstage.read_catalog_file(self.scratch / "gone.json")
        self.assertIn("gone.json", str(ctx.exception))

    def test_an_entity_with_no_name_is_skipped_and_counted(self):
        path = self._file(json.dumps([
            {"kind": "System", "metadata": {"name": "good"}},
            {"kind": "System", "metadata": {}},
            "junk",
        ]))
        c = backstage.read_catalog_file(path)
        self.assertEqual((len(c.entities), c.skipped), (1, 2))

    def test_an_entity_listed_twice_is_read_once_and_the_repeat_counted(self):
        # Read twice, an entity contested its own record with itself, and
        # the held-back sentence read "It and  both claim".
        path = self._file(json.dumps([
            {"kind": "Component", "metadata": {"name": "web", "title": "First"}},
            {"kind": "Group", "metadata": {"name": "team"}},
            {"kind": "Component", "metadata": {"name": "web", "title": "Second"}},
            {"kind": "group", "metadata": {"name": "TEAM", "namespace": "default"}},
            {"kind": "Component", "metadata": {"name": "web", "namespace": "other"}},
        ]))
        c = backstage.read_catalog_file(path)
        self.assertEqual([(e["kind"], e["metadata"]["name"], e["metadata"].get("title")) for e in c.entities],
                         [("Component", "web", "First"), ("Group", "team", None), ("Component", "web", None)])
        self.assertEqual((c.skipped, c.repeats), (0, 2))
        self.assertEqual(backstage.left_out(c), ["2 repeats left out: an entity listed more than once is read once, "
                                                 "as first listed"])

    def test_kind_is_read_in_any_case(self):
        entries = [{"kind": k, "metadata": {"name": "x"}} for k in ("system", "GROUP", "api", "component")]
        c = backstage.read_catalog_file(self._file(json.dumps(entries)))
        self.assertEqual([e["kind"] for e in c.entities], ["System", "Group", "API", "Component"])

    def test_yaml_catalogs_read_too(self):
        c = backstage.read_catalog_file(self._file("- kind: Domain\n  metadata:\n    name: pay\n", "c.yaml"))
        self.assertEqual(c.entities[0]["kind"], "Domain")

    def test_a_catalog_info_file_of_several_documents_says_what_is_expected(self):
        # The bundled reader keeps the last document of several, so without
        # PyYAML this read as a catalog of one entity and every other record
        # would have been reported missing from Backstage.
        text = "kind: System\nmetadata:\n  name: a\n---\nkind: Group\nmetadata:\n  name: b\n"
        with self.assertRaises(backstage.CatalogError) as caught:
            backstage.read_catalog_file(self._file(text, "catalog-info.yaml"))
        message = str(caught.exception)
        self.assertIn("catalog-info.yaml", message)
        self.assertIn("list of entities", message)
        self.assertIn("several documents", message)

    def test_a_file_that_holds_no_list_names_what_is_expected(self):
        for name, text in (("numbers.json", "3"), ("broken.json", "{not json")):
            with self.subTest(name=name):
                with self.assertRaises(backstage.CatalogError) as caught:
                    backstage.read_catalog_file(self._file(text, name))
                self.assertIn(name, str(caught.exception))
                self.assertIn("list of entities", str(caught.exception))


def _entity(kind, name, title=None, annotation=None, **spec):
    meta = {"name": name}
    if title is not None:
        meta["title"] = title
    if annotation is not None:
        meta["annotations"] = {backstage.ID_ANNOTATION: annotation}
    return {"apiVersion": "backstage.io/v1alpha1", "kind": kind, "metadata": meta, "spec": spec}


class TestReconcile(unittest.TestCase):
    """Entities built from records read off the seed at run time, so a
    change to the sample estate moves the records and not the tests."""

    @classmethod
    def setUpClass(cls):
        cls.model = seeded_model()
        cls.settings = backstage.Settings("default", dict(backstage.DEFAULT_LIFECYCLES),
                                          ("Group", "Domain", "System", "API"), "")
        cls.systems = cls.model.all_of("systems")
        counts = {}
        for s in cls.systems:
            counts[normalize(s["name"])] = counts.get(normalize(s["name"]), 0) + 1
        cls.product_of = {}
        for row in cls.model.relation_rows("product_includes_system"):
            cls.product_of.setdefault(str(row["system_id"]), str(row["product_id"]))
        # A name only it has, so a name pass cannot land on another record.
        cls.unique = [s for s in cls.systems if counts[normalize(s["name"])] == 1]

    def _system(self, status=None, owned=False, product=False):
        for s in self.unique:
            if status and s.get("status") != status:
                continue
            if owned and not self.model.get("org_units", str(s.get("owner_org_id") or "")):
                continue
            if product and str(s["system_id"]) not in self.product_of:
                continue
            return s
        self.fail("the seed has no system with status=%s owned=%s product=%s" % (status, owned, product))

    def _run(self, *entities, field_sot=None):
        catalog = backstage.Catalog(entities=list(entities), skipped=0, source="test")
        return backstage.reconcile(self.model, catalog, self.settings, field_sot)

    @staticmethod
    def _rows(result, name, category=None, field=None):
        return [r for r in result.rows if r.entity_ref.endswith("/" + name)
                and (category is None or r.category == category) and (field is None or r.field == field)]

    def _annotated(self, record, **spec):
        return _entity("System", "e-" + record["system_id"].lower(), title=record["name"],
                       annotation=record["system_id"], **spec)

    def test_annotation_and_an_equal_title_are_linked_ok(self):
        s = self._system()
        e = self._annotated(s)
        rows = self._rows(self._run(e), e["metadata"]["name"])
        self.assertEqual([(r.category, r.confidence) for r in rows], [("LINKED_OK", "annotation")])

    def test_a_lifecycle_that_differs_is_a_status_mismatch(self):
        s = self._system(status="Active")
        e = self._annotated(s, lifecycle="deprecated")
        rows = self._rows(self._run(e), e["metadata"]["name"])
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0].category, rows[0].field, rows[0].backstage_value, rows[0].note),
                         ("ATTR_MISMATCH", "status", "Deprecated", "source of truth: model"))

    def test_the_field_owner_file_names_the_winner(self):
        s = self._system(status="Active")
        e = self._annotated(s, lifecycle="deprecated")
        result = self._run(e, field_sot={"systems": {"status": "backstage"}})
        rows = self._rows(result, e["metadata"]["name"], "ATTR_MISMATCH", "status")
        self.assertEqual([r.note for r in rows], ["source of truth: backstage"])

    def test_an_equal_title_without_the_annotation_is_an_unlinked_match(self):
        s = self._system()
        e = _entity("System", "by-name", title=s["name"])
        rows = self._rows(self._run(e), "by-name", "UNLINKED_MATCH")
        self.assertEqual([(r.record_id, r.confidence) for r in rows], [(s["system_id"], "name-exact")])

    def _candidate(self):
        """A system and a title one word off its name: the last word one
        letter short, not the name after normalizing, and close enough for
        the matcher to offer it."""
        matcher = Matcher((str(s["system_id"]), str(s["name"])) for s in self.systems)
        names = {normalize(s["name"]) for s in self.systems}
        for s in self.unique:
            title = s["name"][:-1]
            got = matcher.rank(title, limit=1)
            if normalize(title) not in names and got and got[0].id == s["system_id"] \
                    and got[0].score >= FUZZY_THRESHOLD:
                return s, title
        self.fail("no system name in the seed gives a candidate one letter short")

    def test_a_title_one_word_off_is_a_candidate_never_compared(self):
        s, title = self._candidate()
        e = _entity("System", "near", title=title, lifecycle="deprecated")
        e["metadata"]["description"] = "other words"
        rows = self._rows(self._run(e), "near")
        self.assertEqual([(r.category, r.record_id, r.note) for r in rows],
                         [("CANDIDATE_MATCH", s["system_id"], "Not applied")])

    def test_a_system_the_model_lacks_is_backstage_only(self):
        rows = self._rows(self._run(_entity("System", "zz-not-in-the-model")), "zz-not-in-the-model")
        self.assertEqual([r.category for r in rows], ["BACKSTAGE_ONLY"])

    def test_a_catalog_of_one_system_reconciles_systems_alone(self):
        s = self._system()
        result = self._run(self._annotated(s))
        model_only = {r.record_id for r in result.rows if r.category == "MODEL_ONLY"}
        self.assertEqual(model_only, {x["system_id"] for x in self.systems} - {s["system_id"]})
        self.assertFalse([r for r in result.rows if r.record_type == "org_units"])
        self.assertNotIn("org_units", result.coverage)
        # No field is compared on a record nothing links: its status in the
        # model column read as a value Backstage disagreed with.
        self.assertEqual({(r.field, r.model_value) for r in result.rows if r.category == "MODEL_ONLY"}, {("", "")})

    def test_a_title_that_normalizes_to_nothing_matches_nothing(self):
        record = {"system_id": "SYS-NAMELESS", "name": ""}
        hits = backstage._name_match(_entity("System", "x-", title="---"), {"": [("systems", record)]},
                                     backstage.KINDS[0])
        self.assertEqual(hits.outcome, "none")

    def _set(self, record, key, value):
        """`record[key] = value` for this test alone, put back after it."""
        if key in record:
            self.addCleanup(record.__setitem__, key, record[key])
        else:
            self.addCleanup(record.pop, key, None)
        record[key] = value

    def test_a_backstage_ref_on_the_record_links_the_entity(self):
        # Pass 2: the record names the entity, in any case and with spaces
        # around it, and the entity carries no annotation and another title.
        s = self._system()
        self._set(s, "backstage_ref", "  System:Default/ZZ-Ref-Named  ")
        e = _entity("System", "zz-ref-named", title="A title no record has")
        result = self._run(e)
        rows = self._rows(result, "zz-ref-named")
        self.assertTrue(rows)
        self.assertEqual({(r.record_id, r.confidence) for r in rows}, {(s["system_id"], "linked")})
        self.assertNotIn("UNLINKED_MATCH", {r.category for r in rows})
        catalog = backstage.Catalog(entities=[e], skipped=0, source="test")
        self.assertEqual(backstage.link(self.model, catalog, self.settings),
                         {backstage.entity_ref(e): ("systems", s["system_id"])})

    def _links(self, *entities):
        return backstage.links(self.model, backstage.Catalog(entities=list(entities), skipped=0, source="test"),
                               self.settings)

    def test_a_link_says_which_pass_made_it(self):
        s, by_ref, by_name = self.unique[:3]
        self._set(by_ref, "backstage_ref", "system:default/zz-by-ref")
        annotated = self._annotated(s)
        referred = _entity("System", "zz-by-ref", title="A title no record has")
        named = _entity("System", "zz-by-name", title=by_name["name"])
        got = self._links(annotated, referred, named)
        self.assertEqual({ref: (v.record_type, v.record_id, v.how) for ref, v in got.linked.items()},
                         {backstage.entity_ref(annotated): ("systems", s["system_id"], "annotation"),
                          backstage.entity_ref(referred): ("systems", by_ref["system_id"], "ref"),
                          backstage.entity_ref(named): ("systems", by_name["system_id"], "name")})
        self.assertEqual({r: (v.record_type, v.record_id) for r, v in got.linked.items()},
                         backstage.link(self.model, backstage.Catalog([annotated, referred, named], 0, "test"),
                                        self.settings))

    def test_a_candidate_is_proposed_and_not_linked(self):
        s, title = self._candidate()
        near = _entity("System", "near", title=title)
        got = self._links(near)
        self.assertEqual(got.candidates, {backstage.entity_ref(near): ("systems", s["system_id"])})
        self.assertEqual(got.linked, {})

    def test_an_ambiguous_name_lists_every_record_it_could_be(self):
        first, second = self.unique[:2]
        self._set(first, "backstage_ref", "system:default/zz-shared")
        self._set(second, "backstage_ref", "system:default/zz-shared")
        shared = _entity("System", "zz-shared")
        got = self._links(shared)
        self.assertEqual(got.linked, {})
        self.assertEqual(set(got.ambiguous[backstage.entity_ref(shared)]),
                         {("systems", first["system_id"]), ("systems", second["system_id"])})

    def test_two_records_with_one_backstage_ref_leave_the_entity_ambiguous(self):
        first, second = self.unique[:2]
        self._set(first, "backstage_ref", "system:default/zz-shared")
        self._set(second, "backstage_ref", "System:default/ZZ-Shared")
        rows = self._rows(self._run(_entity("System", "zz-shared")), "zz-shared")
        self.assertEqual([r.category for r in rows], ["AMBIGUOUS"])
        self.assertEqual(set(rows[0].record_id.split(";")), {first["system_id"], second["system_id"]})

    def test_two_entities_with_one_annotation_are_both_ambiguous(self):
        s = self._system()
        a = _entity("System", "first", annotation=s["system_id"])
        b = _entity("System", "second", annotation=s["system_id"])
        result = self._run(a, b)
        self.assertEqual([r.category for r in self._rows(result, "first")], ["AMBIGUOUS"])
        self.assertEqual([r.category for r in self._rows(result, "second")], ["AMBIGUOUS"])
        self.assertEqual(result.coverage["systems"], (0, len(self.systems)))

    def test_a_lifecycle_word_with_no_entry_is_an_unmapped_value(self):
        s = self._system()
        e = self._annotated(s, lifecycle="sunsetting")
        rows = self._rows(self._run(e), e["metadata"]["name"], field="status")
        self.assertEqual([(r.category, r.backstage_value) for r in rows], [("UNMAPPED_VALUE", "sunsetting")])

    def test_an_owner_group_linked_to_the_org_unit_agrees_however_written(self):
        s = self._system(owned=True)
        group = _entity("Group", "x", annotation=s["owner_org_id"])
        for owner in ("x", "group:x", "group:default/x"):
            with self.subTest(owner=owner):
                e = self._annotated(s, owner=owner)
                result = self._run(group, e)
                self.assertEqual(self._rows(result, e["metadata"]["name"], field="owner_org_id"), [])

    def _ref_rows(self, result, entity, field):
        return [(r.category, r.model_value, r.backstage_value, r.note)
                for r in self._rows(result, entity["metadata"]["name"], field=field)]

    def test_a_user_owner_is_an_unresolved_ref_naming_what_backstage_says(self):
        s = self._system(owned=True)
        e = self._annotated(s, owner="user:default/jo")
        self.assertEqual(self._ref_rows(self._run(e), e, "owner_org_id"),
                         [("UNRESOLVED_REF", s["owner_org_id"], "user:default/jo",
                           "The owner is a User, not a Group.")])

    def test_an_owner_no_group_in_the_catalog_has_is_an_unresolved_ref(self):
        s = self._system(owned=True)
        e = self._annotated(s, owner="zz-nobody")
        result = self._run(e)
        self.assertEqual(self._ref_rows(result, e, "owner_org_id"),
                         [("UNRESOLVED_REF", s["owner_org_id"], "zz-nobody",
                           "No Group of that name is in the catalog.")])
        # Still a linked pair: coverage counts it, LINKED_OK does not.
        self.assertEqual(result.coverage["systems"][0], 1)
        self.assertNotIn("LINKED_OK", {r.category for r in self._rows(result, e["metadata"]["name"])})

    def test_an_owner_group_that_links_to_no_org_unit_is_an_unresolved_ref(self):
        # A Group only Backstage has: read as a disagreement, every system
        # it owns was one more mismatch on the field the report escalates.
        s = self._system(owned=True)
        group = _entity("Group", "zz-team-of-its-own")
        e = self._annotated(s, owner="group:default/zz-team-of-its-own")
        result = self._run(group, e)
        self.assertEqual([r.category for r in self._rows(result, "zz-team-of-its-own")], ["BACKSTAGE_ONLY"])
        self.assertEqual(self._ref_rows(result, e, "owner_org_id"),
                         [("UNRESOLVED_REF", s["owner_org_id"], "group:default/zz-team-of-its-own",
                           "The Group links to no org unit.")])

    def test_an_owner_group_linked_to_another_org_unit_is_a_mismatch(self):
        s = self._system(owned=True)
        other = next((o for o in self.model.all_of("org_units") if o["org_unit_id"] != s["owner_org_id"]), None)
        if other is None:
            self.fail("the seed has one org unit")
        group = _entity("Group", "zz-other", annotation=other["org_unit_id"])
        e = self._annotated(s, owner="zz-other")
        self.assertEqual(self._ref_rows(self._run(group, e), e, "owner_org_id"),
                         [("ATTR_MISMATCH", s["owner_org_id"], other["org_unit_id"], "source of truth: model")])

    def test_a_domain_linked_to_the_systems_product_agrees(self):
        s = self._system(product=True)
        domain = _entity("Domain", "d", annotation=self.product_of[s["system_id"]])
        e = self._annotated(s, domain="d")
        self.assertEqual(self._rows(self._run(domain, e), e["metadata"]["name"], field="product"), [])

    def test_a_domain_that_resolves_to_no_product_is_an_unresolved_ref(self):
        s = self._system(product=True)
        product = self.product_of[s["system_id"]]
        absent = self._annotated(s, domain="elsewhere")
        self.assertEqual(self._ref_rows(self._run(absent), absent, "product"),
                         [("UNRESOLVED_REF", product, "elsewhere", "No Domain of that name is in the catalog.")])
        unlinked = self._annotated(s, domain="zz-domain-of-its-own")
        result = self._run(_entity("Domain", "zz-domain-of-its-own"), unlinked)
        self.assertEqual(self._ref_rows(result, unlinked, "product"),
                         [("UNRESOLVED_REF", product, "zz-domain-of-its-own", "The Domain links to no product.")])

    def _bare_interfaces(self):
        """Interfaces through no offered interface: the ones an API may be."""
        return [r for r in self.model.all_of("interfaces")
                if not self.model.get("offered_interfaces", str(r.get("offered_interface_id") or ""))]

    def test_an_api_annotated_with_an_interface_id_links_to_the_interfaces(self):
        record = next((r for r in self._bare_interfaces() if not r.get("offered_interface_id")), None)
        if record is None:
            self.fail("the seed has no interface through no offered interface")
        e = _entity("API", "an-api", title=record["name"], annotation=record["interface_id"])
        result = self._run(e)
        rows = self._rows(result, "an-api")
        self.assertEqual([(r.category, r.record_type) for r in rows], [("LINKED_OK", "interfaces")])
        # One connection linked: the interfaces are compared, the rest missing.
        bare = self._bare_interfaces()
        self.assertEqual(result.coverage["interfaces"], (1, len(bare)))
        self.assertEqual({r.record_id for r in result.rows if r.category == "MODEL_ONLY"
                          and r.record_type == "interfaces"},
                         {x["interface_id"] for x in bare} - {record["interface_id"]})

    def test_an_api_on_an_offered_interface_leaves_the_interfaces_uncompared(self):
        # An API per connection is the export's convention, not a team's: a
        # catalog of real APIs read every connection as missing from it.
        offered = self.model.all_of("offered_interfaces")[0]
        e = _entity("API", "an-offered-api", annotation=offered["offered_interface_id"])
        result = self._run(e)
        self.assertEqual([r for r in result.rows if r.record_type == "interfaces"], [])
        self.assertNotIn("interfaces", result.coverage)
        self.assertIn("offered_interfaces", result.coverage)
        self.assertEqual(result.uncompared, ("interfaces",))

    def test_other_namespaces_are_set_aside_and_components_are_reconciled(self):
        s = self._system()
        elsewhere = self._annotated(s)
        elsewhere["metadata"]["namespace"] = "other"
        result = self._run(_entity("Component", "c"), elsewhere)
        self.assertEqual(result.set_aside, {"other namespaces": 1})
        # The Component is absent from the model, and none of the seed's
        # software components is linked to it; it names no system, so a
        # pull would hold it back, and the note says so rather than promise
        # an add.
        self.assertEqual(result.coverage["software_components"],
                         (0, len(self.model.all_of("software_components"))))
        rows = self._rows(result, "c")
        self.assertEqual([r.category for r in rows], ["BACKSTAGE_ONLY"])
        self.assertTrue(rows[0].note.startswith("In Backstage, absent from the model; a pull holds it back: "
                                                "It names no system (spec.system)"), rows[0].note)

    def test_a_software_component_no_component_links_says_whether_a_pull_retires_it(self):
        model = copy.deepcopy(self.model)
        system, owner = self._system(owned=True)["system_id"], self._system(owned=True)["owner_org_id"]
        # The seed's own, the sample's pulled ones, are left out: this test's
        # three are the ones it reads.
        model.entities["software_components"] = {}
        records = model.entities["software_components"]
        base = {"status": "Active", "system_id": system, "owner_org_id": owner}
        records["SWC-GONE"] = dict(base, software_component_id="SWC-GONE", name="Gone",
                                   backstage_ref="component:default/gone")
        records["SWC-BY-HAND"] = dict(base, software_component_id="SWC-BY-HAND", name="By hand")
        records["SWC-DONE"] = dict(base, software_component_id="SWC-DONE", name="Done", status="Retired",
                                   backstage_ref="component:default/done")
        catalog = backstage.Catalog([_entity("Component", "c")], 0, "test")
        result = backstage.reconcile(model, catalog, self.settings)
        notes = {r.record_id: r.note for r in result.rows if r.category == "MODEL_ONLY"
                 and r.record_type == "software_components"}
        # Only one a pull would retire is said to be: one with no
        # backstage_ref was never Backstage's, and one retired stays so.
        self.assertEqual(notes, {"SWC-GONE": "No Backstage Component is linked to it; a pull retires it.",
                                 "SWC-BY-HAND": "No Backstage Component is linked to it.",
                                 "SWC-DONE": "No Backstage Component is linked to it."})

    @staticmethod
    def _placed(system, *components):
        """Components a pull can place: under `system` and owned by its team,
        both linked by the annotation, in production. One with no system is
        one a pull holds back, and the report says that of it instead."""
        for c in components:
            c["spec"].update(system="placed-system", owner="placed-team", lifecycle="production")
        return [_entity("System", "placed-system", annotation=system["system_id"]),
                _entity("Group", "placed-team", annotation=system["owner_org_id"]), *components]

    def test_a_name_claim_gives_way_to_a_linked_one_in_the_report(self):
        # Two claims once stood equal whatever pass made them, so a
        # Component already linked by backstage_ref read as AMBIGUOUS the
        # day another took the same title. The explicit claim stands.
        model = copy.deepcopy(self.model)
        s = self._system(owned=True)
        model.entities.setdefault("software_components", {})["SWC-WEB"] = {
            "software_component_id": "SWC-WEB", "name": "Web", "status": "Active", "system_id": s["system_id"],
            "owner_org_id": s["owner_org_id"], "backstage_ref": "component:default/web-a"}
        catalog = backstage.Catalog(self._placed(s, _entity("Component", "web-a", title="Web"),
                                                 _entity("Component", "web-b", title="Web")), 0, "test")
        result = backstage.reconcile(model, catalog, self.settings)
        self.assertNotIn("AMBIGUOUS", result.counts)
        self.assertEqual([(r.category, r.record_id) for r in self._rows(result, "web-a")], [("LINKED_OK", "SWC-WEB")])
        self.assertEqual([r.category for r in self._rows(result, "web-b")], ["BACKSTAGE_ONLY"])
        found = backstage.links(model, catalog, self.settings)
        self.assertEqual(found.linked["component:default/web-a"].record_id, "SWC-WEB")
        self.assertEqual(found.contested, {})

    def test_a_software_components_fields_are_backstages_in_the_report(self):
        model = copy.deepcopy(self.model)
        s = self._system(owned=True)
        model.entities.setdefault("software_components", {})["SWC-C"] = {
            "software_component_id": "SWC-C", "name": "Old name", "status": "Active", "system_id": s["system_id"],
            "owner_org_id": s["owner_org_id"], "backstage_ref": "component:default/c"}
        catalog = backstage.Catalog(self._placed(s, _entity("Component", "c", title="New name")), 0, "test")
        rows = [r for r in backstage.reconcile(model, catalog, self.settings).rows if r.category == "ATTR_MISMATCH"]
        self.assertEqual([(r.record_id, r.field, r.note) for r in rows],
                         [("SWC-C", "name", "source of truth: backstage")])

    def test_a_description_ending_in_a_newline_agrees_with_the_same_words(self):
        # A YAML block scalar leaves its newline on the model's value. The
        # seed comes through CSV, which holds none, so one record is given
        # one for this test and put back.
        s = self._system()
        saved = s.get("description")
        self.addCleanup(s.__setitem__, "description", saved)
        s["description"] = "Words as written.\n"
        e = self._annotated(s)
        e["metadata"]["description"] = "Words as written."
        rows = self._rows(self._run(e), e["metadata"]["name"])
        self.assertEqual([r.category for r in rows], ["LINKED_OK"])

    def test_a_description_wrapped_in_backstage_agrees_with_the_same_words_on_one_line(self):
        # The pull compares as a record's file holds text, one line, and so
        # does the report now: it once listed the wrap as a mismatch the
        # pull said there was nothing to do about.
        s = self._system()
        saved = s.get("description")
        self.addCleanup(s.__setitem__, "description", saved)
        s["description"] = "Words as written, on one line."
        e = self._annotated(s)
        e["metadata"]["description"] = "Words as written,\n  on one line.\n"
        self.assertEqual([r.category for r in self._rows(self._run(e), e["metadata"]["name"])], ["LINKED_OK"])
        e["metadata"]["description"] = "Other words,\n  on one line."
        rows = self._rows(self._run(e), e["metadata"]["name"])
        self.assertEqual([(r.category, r.field, r.backstage_value) for r in rows],
                         [("ATTR_MISMATCH", "description", "Other words, on one line.")])

    def test_with_no_title_the_name_is_not_compared(self):
        # Backstage keeps metadata.name to a slug: no model name equals one.
        s = self._system()
        e = _entity("System", "e-" + s["system_id"].lower(), annotation=s["system_id"])
        rows = self._rows(self._run(e), e["metadata"]["name"])
        self.assertEqual([r.category for r in rows], ["LINKED_OK"])

    def test_an_interface_through_an_offered_one_is_not_an_api(self):
        through = next((r for r in self.model.all_of("interfaces")
                        if self.model.get("offered_interfaces", str(r.get("offered_interface_id") or ""))), None)
        if through is None:
            self.fail("the seed has no interface through an offered interface")
        e = _entity("API", "through", title=through["name"], annotation=through["interface_id"])
        result = self._run(e)
        # Not linked, not a candidate, not missing: the export never writes it.
        self.assertNotIn(through["interface_id"], {r.record_id for r in result.rows})
        # And no API links a connection, so the interfaces are not compared.
        self.assertNotIn("interfaces", result.coverage)

    def test_link_holds_the_annotation_and_name_pairs_not_the_candidate(self):
        near, title = self._candidate()
        first, second = [s for s in self.unique if s is not near][:2]
        a = self._annotated(first)
        b = _entity("System", "by-name", title=second["name"])
        c = _entity("System", "near", title=title)
        catalog = backstage.Catalog(entities=[a, b, c], skipped=0, source="test")
        result = backstage.reconcile(self.model, catalog, self.settings)
        self.assertEqual([r.category for r in self._rows(result, "near")], ["CANDIDATE_MATCH"])
        links = backstage.link(self.model, catalog, self.settings)
        self.assertEqual(links, {backstage.entity_ref(a): ("systems", first["system_id"]),
                                 backstage.entity_ref(b): ("systems", second["system_id"])})


class TestAFaithfulCatalog(unittest.TestCase):
    """The promise in one test: the catalog `terrane export backstage`
    writes from the model reads back as no drift at all. A reconciliation
    that finds drift in a faithful copy buries every real finding."""

    def setUp(self):
        self.scratch = Path(tempfile.mkdtemp(prefix=PREFIX))
        self.addCleanup(remove_scratch, self.scratch, PREFIX)

    def test_the_models_own_export_shows_no_drift(self):
        model = seeded_model()
        path = exports.export_backstage(model, self.scratch)[0]
        text = path.read_text(encoding="utf-8")
        documents = [d for d in text.split("\n---\n") if d.strip()]
        entities = [parse_data_text(d, path.name) for d in documents]
        self.assertTrue(entities)
        # What the export leaves out is what Backstage holds already, under
        # the name the record is linked to; the catalog has it beside.
        names = {e["metadata"]["name"] for e in entities}
        self.assertFalse({"org-scheme-connectivity", "sys-statements"} & names)
        entities += [{"kind": "Group", "metadata": {"name": "scheme-connectivity"}, "spec": {"children": []}},
                     {"kind": "System", "metadata": {"name": "statement-generation"}, "spec": {}}]
        catalog = backstage.Catalog(entities=entities, skipped=0, source=str(path))
        result = backstage.reconcile(model, catalog, backstage.load_settings(self.scratch / "no-settings"))
        drift = [r for r in result.rows if r.category != "LINKED_OK"]
        self.assertEqual(drift[:10], [], "%d rows of false drift" % len(drift))
        for record_type, (linked, total) in result.coverage.items():
            with self.subTest(record_type=record_type):
                self.assertEqual(linked, total)
        self.assertEqual(set(result.coverage),
                         {"systems", "org_units", "products", "offered_interfaces", "interfaces"})


class TestASystemsOnlyCatalog(unittest.TestCase):
    """The Systems of the model's own export, without the Groups and Domains
    their owners and domains name: nothing to compare those fields with, so
    no disagreement either."""

    def setUp(self):
        self.scratch = Path(tempfile.mkdtemp(prefix=PREFIX))
        self.addCleanup(remove_scratch, self.scratch, PREFIX)

    def test_owners_and_domains_with_nothing_to_resolve_to_are_no_mismatch(self):
        model = seeded_model()
        path = exports.export_backstage(model, self.scratch)[0]
        documents = [d for d in path.read_text(encoding="utf-8").split("\n---\n") if d.strip()]
        entities = [e for e in (parse_data_text(d, path.name) for d in documents) if e.get("kind") == "System"]
        self.assertTrue(entities)
        entities.append({"kind": "System", "metadata": {"name": "statement-generation"}, "spec": {}})
        catalog = backstage.Catalog(entities=entities, skipped=0, source=str(path))
        result = backstage.reconcile(model, catalog, backstage.load_settings(self.scratch / "no-settings"))
        self.assertEqual([r for r in result.rows if r.category == "ATTR_MISMATCH"
                          and r.field in ("owner_org_id", "product")][:5], [])
        unresolved = [r for r in result.rows if r.category == "UNRESOLVED_REF"]
        self.assertTrue(unresolved)
        self.assertEqual({r.note for r in unresolved},
                         {"No Group of that name is in the catalog.", "No Domain of that name is in the catalog."})
        linked, total = result.coverage["systems"]
        self.assertEqual(linked, total)


class TestTheReportWriter(unittest.TestCase):
    """What the Markdown makes of text Backstage wrote: a description is
    routinely several lines, and one holding a pipe broke its table row."""

    @classmethod
    def setUpClass(cls):
        cls.model = seeded_model()
        cls.settings = backstage.Settings("default", dict(backstage.DEFAULT_LIFECYCLES),
                                          ("Group", "Domain", "System", "API"), "")

    def setUp(self):
        self.scratch = Path(tempfile.mkdtemp(prefix=PREFIX))
        self.addCleanup(remove_scratch, self.scratch, PREFIX)

    def _report(self, *entities):
        catalog = backstage.Catalog(entities=list(entities), skipped=0, source="test")
        result = backstage.reconcile(self.model, catalog, self.settings)
        md = backstage.write_drift_markdown(result, self.scratch / "r.md", self.model).read_text(encoding="utf-8")
        return result, md

    @staticmethod
    def _table(text, heading):
        lines = text.split("\n")
        start = lines.index(heading) + 2
        end = start
        while end < len(lines) and lines[end].startswith("|"):
            end += 1
        return lines[start:end]

    def test_free_text_stays_inside_its_cell(self):
        import csv
        import re

        system = self.model.all_of("systems")[0]
        description = "First line | with a pipe\nsecond line\n\n## heading"
        e = _entity("System", "e-pipe", annotation=system["system_id"])
        e["metadata"]["description"] = description
        result, md = self._report(e)
        table = self._table(md, "## Attribute mismatches")
        unescaped = [len(re.findall(r"(?<!\\)\|", line)) for line in table]
        self.assertGreater(len(unescaped), 2)
        self.assertEqual(set(unescaped), {unescaped[0]}, table)
        self.assertNotIn("## heading", md.split("\n"))
        self.assertIn("First line \\| with a pipe second line ## heading", md)
        path = backstage.write_drift_csv(result, self.scratch / "drift.csv")
        with path.open(encoding="utf-8", newline="") as handle:
            kept = [r["backstage_value"] for r in csv.DictReader(handle) if r["field"] == "description"]
        # Whole, and on one line: as a record's file would hold it, which is
        # how the report and the pull both compare it.
        self.assertEqual(kept, ["First line | with a pipe second line ## heading"])

    def test_a_long_value_is_cut_with_an_ellipsis(self):
        system = self.model.all_of("systems")[0]
        e = _entity("System", "e-long", annotation=system["system_id"])
        e["metadata"]["description"] = "word " * 60
        _result, md = self._report(e)
        row = [line for line in self._table(md, "## Attribute mismatches") if "`description`" in line][0]
        cell = row.split(" | ")[3]
        self.assertTrue(cell.endswith("…"), cell)
        self.assertLessEqual(len(cell), 120)

    def test_uncompared_interfaces_are_said_under_coverage(self):
        offered = self.model.all_of("offered_interfaces")[0]
        _result, md = self._report(_entity("API", "an-offered-api", annotation=offered["offered_interface_id"]))
        coverage = md.split("## Coverage")[1].split("## Findings")[0]
        self.assertIn("No API in the catalog is a connection of the model's, so interfaces are not compared.",
                      coverage)
        self.assertNotIn("| Interfaces |", md)

    def test_the_rows_left_out_of_the_markdown_are_pointed_at(self):
        system = self.model.all_of("systems")[0]
        _result, md = self._report(_entity("System", "e-one", annotation=system["system_id"]))
        self.assertIn("`drift.csv`", md.split("## Findings")[1].split("## How to read this")[0])

    def test_the_unlinked_match_action_is_the_annotation_alone(self):
        actions = dict(backstage._ACTIONS)
        self.assertEqual(actions["UNLINKED_MATCH"],
                         "Annotate the entity with `architecture-as-code/id` to make the link durable.")
        self.assertEqual(actions["UNRESOLVED_REF"], "Link the System, Group or Domain first, unless the note says a "
                                                    "pull brings the Group in; then the comparison can be made.")


READ_ONLY = "Read-only. Nothing was written to Backstage or to the model."


class TestTheReportAndTheCommand(unittest.TestCase):
    """The shipped sample against the seed, the two writers, and the command
    and the render that run them, in a seeded sandbox of their own: the
    command reads its settings from the estate's `60_SOURCES/backstage/`,
    which no sandbox carries unless it is copied in."""

    @classmethod
    def setUpClass(cls):
        cls.sample = backstage.sample_catalog(REPO)
        cls.model = seeded_model()
        cls.sandbox = Sandbox(seed=True)
        cls.root = cls.sandbox.__enter__()
        shutil.copytree(REPO / "60_SOURCES" / "backstage", cls.root / "60_SOURCES" / "backstage")

    @classmethod
    def tearDownClass(cls):
        cls.sandbox.__exit__(None, None, None)

    def setUp(self):
        self.scratch = Path(tempfile.mkdtemp(prefix=PREFIX))
        self.addCleanup(remove_scratch, self.scratch, PREFIX)

    def _result(self):
        self.assertIsNotNone(self.sample, "60_SOURCES/backstage/sample_catalog.json is missing")
        settings = backstage.load_settings(REPO / "60_SOURCES" / "backstage")
        sot = backstage.load_field_sot(REPO / "60_SOURCES" / "backstage" / "field_sot.yaml")
        return backstage.reconcile(self.model, backstage.read_catalog_file(self.sample), settings, sot)

    def _main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["--root", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()

    def test_the_csv_has_the_rows_fields_and_unix_line_endings(self):
        result = self._result()
        path = backstage.write_drift_csv(result, self.scratch / "drift.csv")
        data = path.read_bytes()
        self.assertNotIn(b"\r\n", data)
        lines = data.decode("utf-8").splitlines()
        self.assertEqual(lines[0], ",".join(backstage.DriftRow._fields))
        self.assertEqual(len(lines) - 1, len(result.rows))

    def test_the_markdown_names_every_category_it_counts(self):
        result = self._result()
        text = backstage.write_drift_markdown(result, self.scratch / "r.md", self.model).read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Backstage catalog drift report"))
        for category in result.counts:
            with self.subTest(category=category):
                self.assertIn("`%s`" % category, text)
        self.assertIn("nothing was written to Backstage", text)

    def test_the_sample_shows_every_category(self):
        result = self._result()
        # Not UNLINKED_MATCH: the estate is what a pull of this catalog left,
        # and a pull writes backstage_ref on every record a name matched.
        # The matching tests above hold that category.
        self.assertGreaterEqual(set(result.counts), {"LINKED_OK", "ATTR_MISMATCH", "CANDIDATE_MATCH",
                                                     "BACKSTAGE_ONLY", "MODEL_ONLY", "UNMAPPED_VALUE"})
        # Every software component the seed holds came from the sample's
        # Components, so each is linked; the one Component a pull holds
        # back is in Backstage alone, and the row says why. Nothing of the
        # sample is set aside.
        held = self.model.all_of("software_components")
        self.assertEqual(result.coverage["software_components"], (len(held), len(held)))
        self.assertEqual([r.note for r in result.rows if r.category == "BACKSTAGE_ONLY"
                          and r.entity_ref.startswith("component:")],
                         ["In Backstage, absent from the model; a pull holds it back: Its system, "
                          "system:default/branch-teller, is linked to no system in the model, and a pull never "
                          "creates one."])
        self.assertEqual(result.set_aside, {})

    def test_the_command_writes_both_files_and_exits_0(self):
        out = self.scratch / "out"
        code, stdout, err = self._main("backstage", "drift", "--catalog", str(self.sample), "--out", str(out))
        self.assertEqual(code, 0, err)
        self.assertTrue((out / "drift_report.md").is_file())
        self.assertTrue((out / "drift.csv").is_file())
        self.assertTrue(stdout.rstrip().endswith(READ_ONLY), stdout)

    def test_settings_that_cannot_be_used_exit_2_before_any_report(self):
        # In an estate of its own: the sandbox shared by this class keeps the
        # shipped settings.
        with Sandbox(seed=True) as root:
            folder = root / "60_SOURCES" / "backstage"
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "source.yaml").write_text("tool: backstage\nlifecycles:\n  production: Live\n",
                                                encoding="utf-8")
            out = self.scratch / "out"
            err = io.StringIO()
            with redirect_stdout(io.StringIO()), redirect_stderr(err):
                code = cli.main(["--root", str(root), "backstage", "drift", "--catalog", str(self.sample),
                                 "--out", str(out)])
        self.assertEqual(code, 2)
        self.assertEqual(len(err.getvalue().strip().splitlines()), 1, err.getvalue())
        self.assertIn("Live", err.getvalue())
        self.assertFalse(out.exists())

    def test_a_missing_or_broken_catalog_exits_2_without_a_traceback(self):
        broken = self.scratch / "broken.yaml"
        broken.write_text("kind: System\n", encoding="utf-8")
        for catalog in (self.scratch / "gone.json", broken):
            with self.subTest(catalog=catalog.name):
                out = self.scratch / ("out-" + catalog.stem)
                code, stdout, err = self._main("backstage", "drift", "--catalog", str(catalog), "--out", str(out))
                self.assertEqual(code, 2)
                self.assertEqual(len(err.strip().splitlines()), 1, err)
                self.assertIn(catalog.name, err)
                self.assertNotIn("Traceback", err)
                self.assertFalse(out.exists())

    def test_an_out_that_cannot_be_written_exits_2_without_a_traceback(self):
        # A folder asked for under a file: the report was the last thing the
        # command did, and its failure was a traceback after all the work.
        taken = self.scratch / "taken"
        taken.write_text("a file, not a folder\n", encoding="utf-8")
        code, stdout, err = self._main("backstage", "drift", "--catalog", str(self.sample),
                                       "--out", str(taken / "out"))
        self.assertEqual(code, 2)
        self.assertEqual(len(err.strip().splitlines()), 1, err)
        self.assertIn("taken", err)
        self.assertNotIn("Traceback", err)
        self.assertNotIn(READ_ONLY, stdout)

    def test_another_catalog_without_out_leaves_the_samples_report_alone(self):
        # The default folder is the one `terrane refresh` regenerates from
        # the sample: a real catalog's report written there was committed
        # output changed by a read-only command, and gone at the next refresh.
        other = self.scratch / "other.json"
        shutil.copyfile(self.sample, other)
        default = self.root / "70_ARTIFACTS" / "backstage" / "drift_report.md"
        before = default.read_bytes() if default.is_file() else None
        code, stdout, err = self._main("backstage", "drift", "--catalog", str(other))
        self.assertEqual(code, 2)
        self.assertEqual(len(err.strip().splitlines()), 1, err)
        self.assertIn("--out", err)
        self.assertEqual(default.read_bytes() if default.is_file() else None, before)

    def test_the_sample_without_out_writes_where_refresh_does(self):
        # The estate's own copy: the repository's is another catalog to it.
        code, stdout, err = self._main("backstage", "drift", "--catalog", str(backstage.sample_catalog(self.root)))
        self.assertEqual(code, 0, err)
        self.assertTrue((self.root / "70_ARTIFACTS" / "backstage" / "drift_report.md").is_file())

    def test_the_command_says_when_interfaces_were_not_compared(self):
        # The report said it and the console did not: a reader of the
        # summary alone took the missing interfaces line for none missing.
        self.assertIn("interfaces", self._result().uncompared)
        code, stdout, err = self._main("backstage", "drift", "--catalog", str(self.sample),
                                       "--out", str(self.scratch / "out"))
        self.assertEqual(code, 0, err)
        self.assertIn(backstage.INTERFACES_NOT_COMPARED, stdout)

    def test_render_regenerates_the_sample_report(self):
        out = self.scratch / "render"
        view = load_views(self.root / "30_VIEWS")[0].view_id
        code, stdout, err = self._main("render", "--out", str(out), "--view", view, "--format", "mermaid")
        self.assertEqual(code, 0, err)
        report = (out / "backstage" / "drift_report.md").read_text(encoding="utf-8")
        self.assertIn("`60_SOURCES/backstage/sample_catalog.json`", report)
        self.assertTrue((out / "backstage" / "drift.csv").is_file())

    def test_the_index_links_the_report_with_the_linked_systems(self):
        # A committed report nothing links to is one nobody finds: the
        # ServiceNow report has had its row in the index since it was made.
        text = cli._render_index(seeded_model(), {}, backstage=(5, 111))
        self.assertIn("| [Backstage drift report](backstage/drift_report.md) | 5 of 111 systems linked", text)
        self.assertIn("## Reconciliation", text)
        self.assertNotIn("Backstage drift report", cli._render_index(seeded_model(), {}))

    def test_the_committed_index_links_the_committed_report(self):
        result = self._result()
        linked, total = result.coverage["systems"]
        text = (REPO / "70_ARTIFACTS" / "INDEX.md").read_text(encoding="utf-8")
        self.assertIn("| [Backstage drift report](backstage/drift_report.md) | %d of %d systems linked"
                      % (linked, total), text)


class TestTheSourcesPage(unittest.TestCase):
    """The Backstage folder on Settings > Sources: a comparing source beside
    the CMDB's, counted by the same reconciliation `terrane backstage drift`
    runs, and the CMDB's card no different for it."""

    @classmethod
    def setUpClass(cls):
        from terrane import sources

        cls.sources = sources
        cls.model = seeded_model()
        cls.sandbox = Sandbox(seed=True)
        cls.root = cls.sandbox.__enter__()
        for name in ("backstage", "servicenow"):
            shutil.copytree(REPO / "60_SOURCES" / name, cls.root / "60_SOURCES" / name)
        cls.listed = {s["id"]: s for s in sources.list_sources(cls.root)}

    @classmethod
    def tearDownClass(cls):
        cls.sandbox.__exit__(None, None, None)

    def test_the_backstage_folder_is_listed_as_a_comparing_source(self):
        entry = self.listed["backstage"]
        self.assertEqual(entry, {"id": "backstage", "name": "Backstage catalog", "kind": "compares",
                                 "tool": "backstage", "files": ["sample_catalog.json"], "makes": [],
                                 "description": "", "last": None, "simple": False,
                                 "export": "60_SOURCES/backstage"})

    def test_its_counts_are_the_drift_commands(self):
        folder = self.root / "60_SOURCES" / "backstage"
        catalog = backstage.read_catalog_file(folder / "sample_catalog.json")
        expected = backstage.reconcile(self.model, catalog, backstage.load_settings(folder),
                                       backstage.load_field_sot(folder / "field_sot.yaml"))
        counted = self.sources.compare_counts(self.model, self.root, self.listed["backstage"])
        self.assertEqual(counted["counts"], dict(expected.counts))
        # The entities reconciled, as the report counts them. Every entity
        # of the sample is of a reconciled kind in the namespace read, its
        # three Components included now that software components are
        # compared, so all of them count.
        self.assertEqual(counted["records"], len(catalog.entities) - sum(expected.set_aside.values()))
        self.assertEqual(counted["records"], len(catalog.entities))
        self.assertIn("BACKSTAGE_ONLY", counted["counts"])

    def test_a_backstage_folder_whose_settings_do_not_read_is_still_listed(self):
        # The card says what is wrong; a folder that vanished said nothing.
        folder = Path(tempfile.mkdtemp(prefix=PREFIX))
        self.addCleanup(remove_scratch, folder, PREFIX)
        (folder / "60_SOURCES" / "backstage").mkdir(parents=True)
        (folder / "60_SOURCES" / "backstage" / "source.yaml").write_text("tool: [backstage\n", encoding="utf-8")
        entry = {s["id"]: s for s in self.sources.list_sources(folder)}.get("backstage")
        self.assertIsNotNone(entry)
        self.assertEqual((entry["kind"], entry["tool"]), ("compares", "backstage"))
        with self.assertRaises(Exception):
            self.sources.compare_counts(self.model, folder, entry)

    def test_servicenow_is_listed_as_before(self):
        self.assertEqual(self.listed["servicenow"], {
            "id": "servicenow", "name": "ServiceNow CMDB", "kind": "compares",
            "files": ["sample_business_capability_export.csv", "sample_cmdb_ci_export.csv",
                      "sample_information_object_export.csv", "sample_technology_service_export.csv"],
            "makes": [], "description": "", "last": None, "simple": False, "export": "60_SOURCES/servicenow"})

    def test_a_backstage_folder_without_a_catalog_lists_no_files_and_counts_nothing(self):
        # An estate that keeps the settings and fetches with --url has no
        # file to count; the card says so instead of failing to read.
        folder = Path(tempfile.mkdtemp(prefix=PREFIX))
        self.addCleanup(remove_scratch, folder, PREFIX)
        (folder / "60_SOURCES" / "backstage").mkdir(parents=True)
        shutil.copy(REPO / "60_SOURCES" / "backstage" / "source.yaml", folder / "60_SOURCES" / "backstage")
        entry = {s["id"]: s for s in self.sources.list_sources(folder)}["backstage"]
        self.assertEqual(entry["files"], [])
        self.assertEqual(self.sources.compare_counts(self.model, folder, entry),
                         {"records": 0, "counts": {}, "pulled": self._pulled()})

    def _pulled(self):
        """Counted here the long way: every record of every kind."""
        from terrane.schema import ENTITY_TYPES

        return sum(1 for t in ENTITY_TYPES for r in self.model.all_of(t)
                   if str(r.get("source") or "").strip().lower() == "backstage" and r.get("backstage_ref"))

    def test_the_card_counts_what_a_pull_brought_in(self):
        # The card said "Never written" of a source whose pull had written
        # eight records: the sample's seven software components and the team
        # brought in to own one. A record written by hand and linked later
        # carries a backstage_ref and no source of Backstage, and is not one.
        counted = self.sources.compare_counts(self.model, self.root, self.listed["backstage"])
        self.assertEqual(counted["pulled"], self._pulled())
        self.assertEqual(counted["pulled"], len(self.model.all_of("software_components")) + 1)
        model = copy.deepcopy(self.model)
        for record in model.all_of("software_components"):
            record["source"] = "Hand"
        for record in model.all_of("org_units"):
            record.pop("backstage_ref", None)
        self.assertEqual(self.sources.compare_counts(model, self.root, self.listed["backstage"])["pulled"], 0)


ENDPOINT = "/api/catalog/entities/by-query"
SECRET = "s3cret-value"


def _entities(n):
    return [{"apiVersion": "backstage.io/v1alpha1", "kind": "system",
             "metadata": {"name": "system-%d" % i, "title": "System %d" % i}, "spec": {}} for i in range(n)]


def _serve(behave):
    """A catalog server on a port the system picks, and what it was asked.
    `behave(handler, offset)` may answer the request itself and return True."""
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # the test output stays clean
            pass

        def do_GET(self):  # noqa: N802
            requests.append((self.path, self.headers.get("Authorization")))
            parts = urlsplit(self.path)
            cursor = (parse_qs(parts.query).get("cursor") or [""])[0]
            offset = int(cursor[1:]) if cursor[1:].isdigit() else 0
            if behave and behave(self, offset):
                return
            if parts.path != ENDPOINT:
                self._send(404, {"error": "not found"})
                return
            items = _entities(5)
            # Pages of two whatever the limit asked, so the command's
            # default page size still pages.
            body = {"items": items[offset:offset + 2], "totalItems": 5, "pageInfo": {}}
            if offset + 2 < 5:
                body["pageInfo"]["nextCursor"] = "c%d" % (offset + 2)
            self._send(200, body)

        def _send(self, code, body, headers=()):
            data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            for name, value in headers:
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, requests


class TestFetch(unittest.TestCase):
    """The catalog read from Backstage itself, against a server on this machine."""

    def setUp(self):
        self.behave = None
        self.server, self.requests = _serve(lambda handler, offset: self.behave(handler, offset)
                                            if self.behave else False)
        self.addCleanup(self._stop, self.server)
        self.base = "http://127.0.0.1:%d" % self.server.server_address[1]
        self.scratch = Path(tempfile.mkdtemp(prefix=PREFIX))
        self.addCleanup(remove_scratch, self.scratch, PREFIX)

    @staticmethod
    def _stop(server):
        server.shutdown()
        server.server_close()

    def test_every_page_is_read(self):
        catalog = backstage.fetch_catalog(self.base, page_size=2)
        self.assertEqual([e["metadata"]["name"] for e in catalog.entities], ["system-%d" % i for i in range(5)])
        self.assertEqual(len(self.requests), 3)
        self.assertTrue(all(p.startswith(ENDPOINT + "?") and "limit=2" in p for p, _a in self.requests),
                        self.requests)
        self.assertEqual(["cursor=" in p for p, _a in self.requests], [False, True, True])
        # Normalized as a file's entities are: the kind in Backstage's capitals.
        self.assertEqual({e["kind"] for e in catalog.entities}, {"System"})
        self.assertEqual((catalog.skipped, catalog.source), (0, self.base))

    def test_the_token_is_sent_as_a_bearer_header(self):
        backstage.fetch_catalog(self.base, token=SECRET)
        self.assertEqual({a for _p, a in self.requests}, {"Bearer " + SECRET})

    def test_no_token_sends_no_header(self):
        backstage.fetch_catalog(self.base)
        self.assertEqual({a for _p, a in self.requests}, {None})

    def test_a_failure_part_way_is_an_error(self):
        def behave(handler, offset):
            if offset:
                handler._send(500, {"error": "boom"})
                return True
            return False
        self.behave = behave
        with self.assertRaises(backstage.CatalogError) as caught:
            backstage.fetch_catalog(self.base)
        self.assertIn("500", str(caught.exception))
        self.assertEqual(len(self.requests), 2)

    def test_the_token_is_in_no_error_message(self):
        def behave(handler, offset):
            handler._send(401, {"error": {"name": "AuthenticationError", "message": "bad token"}})
            return True
        self.behave = behave
        with self.assertRaises(backstage.CatalogError) as caught:
            backstage.fetch_catalog(self.base + "/?q=1", token=SECRET)
        error = caught.exception
        told = "".join(traceback.format_exception(type(error), error, error.__traceback__))
        for text in (str(error), repr(error), told):
            self.assertNotIn(SECRET, text)
        self.assertIn("401", str(error))
        self.assertIn(backstage.TOKEN_ENV, str(error))
        self.assertIsNone(error.__cause__)
        self.assertTrue(error.__suppress_context__)

    def test_a_token_a_header_cannot_carry_is_refused_without_echoing_it(self):
        with self.assertRaises(backstage.CatalogError) as caught:
            backstage.fetch_catalog(self.base, token=SECRET + "\r\nX-Evil: 1")
        self.assertNotIn(SECRET, str(caught.exception))
        self.assertEqual(self.requests, [])

    def test_plain_http_off_the_machine_is_refused_with_a_token(self):
        class Attempted(Exception):
            pass

        def no_connection(*args, **kwargs):
            raise Attempted()

        with mock.patch.object(backstage.catalog, "_opener", side_effect=no_connection) as opener:
            with self.assertRaises(backstage.CatalogError) as caught:
                backstage.fetch_catalog("http://backstage.example.com", token="t")
            self.assertEqual(opener.call_count, 0)
            self.assertIn("https", str(caught.exception))
            # Attempted, not refused: no token, or a token to this machine.
            for address, token in (("http://backstage.example.com", None), ("http://localhost:7007", "t"),
                                   ("http://[::1]:7007", "t"), ("http://127.0.0.2", "t")):
                with self.subTest(address=address, token=token):
                    with self.assertRaises(Attempted):
                        backstage.fetch_catalog(address, token=token)
        catalog = backstage.fetch_catalog(self.base, token="t")
        self.assertEqual(len(catalog.entities), 5)

    def test_only_http_and_https_are_read(self):
        for address in ("file:///etc/passwd", "ftp://x", "backstage.example.com", "https://user:pass@x.example.com",
                        "https://"):
            with self.subTest(address=address):
                with mock.patch.object(backstage.catalog, "_opener", side_effect=AssertionError("no request")):
                    with self.assertRaises(backstage.CatalogError) as caught:
                        backstage.fetch_catalog(address)
                self.assertNotIn("pass", str(caught.exception))

    def test_a_redirect_to_another_host_is_not_followed(self):
        other, seen = _serve(None)
        self.addCleanup(self._stop, other)
        target = "http://localhost:%d%s" % (other.server_address[1], ENDPOINT)

        def behave(handler, offset):
            handler._send(302, b"", headers=[("Location", target)])
            return True
        self.behave = behave
        with self.assertRaises(backstage.CatalogError) as caught:
            backstage.fetch_catalog(self.base, token=SECRET)
        self.assertIn("redirect", str(caught.exception).lower())
        self.assertEqual(seen, [])

    def test_a_redirect_to_another_port_of_the_same_host_is_not_followed(self):
        other, seen = _serve(None)
        self.addCleanup(self._stop, other)
        target = "http://127.0.0.1:%d%s" % (other.server_address[1], ENDPOINT)
        self.behave = lambda handler, offset: handler._send(302, b"", headers=[("Location", target)]) or True
        with self.assertRaises(backstage.CatalogError) as caught:
            backstage.fetch_catalog(self.base, token=SECRET)
        self.assertIn("redirect", str(caught.exception).lower())
        self.assertEqual(seen, [])

    def test_a_redirect_to_another_scheme_is_not_followed(self):
        # Same host and port, https: no TLS server answers, and none needs
        # to, since the refusal comes before any second request.
        port = self.server.server_address[1]
        for target in ("https://127.0.0.1:%d%s" % (port, ENDPOINT), "https://127.0.0.1%s" % ENDPOINT):
            with self.subTest(target=target):
                del self.requests[:]
                self.behave = lambda handler, offset, target=target: handler._send(
                    302, b"", headers=[("Location", target)]) or True
                with self.assertRaises(backstage.CatalogError) as caught:
                    backstage.fetch_catalog(self.base, token=SECRET)
                self.assertIn("redirect", str(caught.exception).lower())
                self.assertEqual(len(self.requests), 1)

    def test_an_entity_on_two_pages_is_read_once_and_the_repeat_counted(self):
        # A catalog that changes while it is paged can list one entity on
        # two pages; the file reader's rule holds for the fetch.
        def behave(handler, offset):
            pages = {0: (_entities(5)[0:2], "c2"), 2: (_entities(5)[1:3], "")}
            items, cursor = pages[offset]
            handler._send(200, {"items": items, "pageInfo": {"nextCursor": cursor} if cursor else {}})
            return True
        self.behave = behave
        catalog = backstage.fetch_catalog(self.base, page_size=2)
        self.assertEqual([e["metadata"]["name"] for e in catalog.entities], ["system-0", "system-1", "system-2"])
        self.assertEqual((catalog.skipped, catalog.repeats), (0, 1))

    def test_a_server_that_never_answers_did_not_answer_in_time(self):
        import time

        def behave(handler, offset):
            time.sleep(1.0)
            try:
                handler._send(200, {"items": [], "pageInfo": {}})
            except OSError:  # the client has gone, as it should have
                pass
            return True
        self.behave = behave
        with self.assertRaises(backstage.CatalogError) as caught:
            backstage.fetch_catalog(self.base, timeout=0.3)
        self.assertIn("did not answer within 0.3 seconds", str(caught.exception))

    def test_a_redirect_within_the_address_is_followed(self):
        def behave(handler, offset):
            if handler.path.startswith("/old"):
                handler._send(301, b"", headers=[("Location", ENDPOINT + handler.path[len("/old"):])])
                return True
            return False
        self.behave = behave
        with mock.patch.object(backstage.catalog, "ENTITIES_PATH", "/old"):
            catalog = backstage.fetch_catalog(self.base, token=SECRET)
        self.assertEqual(len(catalog.entities), 5)
        self.assertEqual({a for _p, a in self.requests}, {"Bearer " + SECRET})

    def test_a_cursor_that_repeats_is_an_error(self):
        def behave(handler, offset):
            handler._send(200, {"items": _entities(1), "pageInfo": {"nextCursor": "again"}})
            return True
        self.behave = behave
        with self.assertRaises(backstage.CatalogError):
            backstage.fetch_catalog(self.base)
        self.assertEqual(len(self.requests), 2)

    def test_a_body_that_is_no_catalog_is_an_error_naming_the_address(self):
        for body in (b"<html>sign in</html>", b"[1, 2]", b'{"items": 3}', b"\xff\xfe"):
            with self.subTest(body=body):
                self.behave = lambda handler, offset, body=body: handler._send(200, body) or True
                with self.assertRaises(backstage.CatalogError) as caught:
                    backstage.fetch_catalog(self.base)
                self.assertIn(self.base, str(caught.exception))
                self.assertNotIn("sign in", str(caught.exception))

    def test_the_command_reads_the_token_from_the_environment(self):
        out = self.scratch / "out"
        stdout, stderr = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, {backstage.TOKEN_ENV: SECRET}):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = cli.main(["--root", str(seeded_root()), "backstage", "drift", "--url", self.base,
                                 "--out", str(out)])
        self.assertEqual(code, 0, stderr.getvalue())
        self.assertEqual({a for _p, a in self.requests}, {"Bearer " + SECRET})
        self.assertNotIn(SECRET, stdout.getvalue() + stderr.getvalue())
        self.assertIn("Read 5 entities from %s" % self.base, stdout.getvalue())
        self.assertTrue((out / "drift_report.md").is_file())

    def test_a_failed_fetch_exits_2_with_one_line_and_no_report(self):
        self.behave = lambda handler, offset: handler._send(503, {"error": "down"}) or True
        out = self.scratch / "out"
        stdout, stderr = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, {backstage.TOKEN_ENV: SECRET}):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = cli.main(["--root", str(seeded_root()), "backstage", "drift", "--url", self.base,
                                 "--out", str(out)])
        self.assertEqual(code, 2)
        self.assertEqual(len(stderr.getvalue().strip().splitlines()), 1, stderr.getvalue())
        self.assertNotIn(SECRET, stdout.getvalue() + stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
