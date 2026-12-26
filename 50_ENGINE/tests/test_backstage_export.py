"""The way out to Backstage and the check at a service's own door: the
catalog the export writes, the pages beside it, what a pull keeps of the
dependencies, and `terrane backstage check`.

What Backstage takes was learned from a stock one: it refused every Group
the export wrote before 2026-12-24, for want of `children`, and nothing here
had noticed, since every test read the file with Terrane's own reader.
"""

from __future__ import annotations

import copy
import io
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fixture import REPO, Sandbox, remove_scratch, seeded_model, seeded_views, teardown_shared  # noqa: E402

from terrane import backstage, cli, impact  # noqa: E402
from terrane.backstage import dependencies, docs as docs_module  # noqa: E402
from terrane.backstage.export import entity_name, entity_yaml, quoted, tag  # noqa: E402
from terrane.loader import parse_data_text  # noqa: E402
from terrane.model import load as load_model  # noqa: E402

PREFIX = "aac-bs-export-"
NAME = re.compile(r"^[A-Za-z0-9]+([-_.][A-Za-z0-9]+)*$")
TAG = re.compile(r"^[a-z0-9:+#]+(-[a-z0-9:+#]+)*$")


def tearDownModule():  # noqa: N802
    teardown_shared()


def _settings(**given):
    base = dict(namespace="default", lifecycles=dict(backstage.DEFAULT_LIFECYCLES),
                publish=("Group", "Domain", "System", "API"), app_url="")
    return backstage.Settings(**dict(base, **given))


def _by_name(found):
    return {(e["kind"], e["metadata"]["name"]): e for e in found.entities}


class TestNames(unittest.TestCase):
    def test_a_name_backstage_takes(self):
        for given, wanted in (("SYS-AUTH", "sys-auth"), ("a--b", "a-b"), ("a_.b", "a_b"), ("Crédit & Co.", "credit-co"),
                              ("...", "unnamed"), ("日本", "unnamed")):
            with self.subTest(given=given):
                self.assertEqual(entity_name(given), wanted)
                self.assertRegex(entity_name(given), NAME)

    def test_two_long_ids_stay_two_names(self):
        one, two = entity_name("SYS-" + "A" * 80 + "-1"), entity_name("SYS-" + "A" * 80 + "-2")
        self.assertNotEqual(one, two)
        for name in (one, two):
            self.assertLessEqual(len(name), 63)
            self.assertRegex(name, NAME)

    def test_a_tag_backstage_takes(self):
        for given, wanted in (("Real Time", "real-time"), ("a_b", "a-b"), ("c++", "c++"), ("v1.2", "v1-2"), ("--", "")):
            with self.subTest(given=given):
                self.assertEqual(tag(given), wanted)

    def test_an_entity_reads_back_as_it_was(self):
        entity = {"kind": "Group", "metadata": {"name": "a", "title": "x: # \"y\"", "links": [
            {"url": "https://a/#b=1&c=2", "title": "T"}, {"url": "https://b"}], "tags": [], "annotations": {"k": None}},
            "spec": {"type": "team", "children": []}}
        self.assertEqual(parse_data_text(entity_yaml(entity), "entity"), {
            "kind": "Group", "metadata": {"name": "a", "title": "x: # \"y\"", "links": [
                {"url": "https://a/#b=1&c=2", "title": "T"}, {"url": "https://b"}]},
            "spec": {"type": "team", "children": []}})


class TestTheCatalog(unittest.TestCase):
    def setUp(self):
        self.model = seeded_model()

    def test_every_entity_is_one_a_backstage_takes(self):
        found = backstage.entities(self.model, _settings(app_url="https://terrane.example.com/"), {"system-architecture"})
        required = {"Group": ("type", "children"), "Domain": ("owner",), "System": ("owner",),
                    "API": ("type", "lifecycle", "owner", "definition")}
        seen = set()
        for entity in found.entities:
            meta, spec = entity["metadata"], entity["spec"]
            with self.subTest(name=meta["name"]):
                self.assertRegex(meta["name"], NAME)
                self.assertLessEqual(len(meta["name"]), 63)
                for word in meta["tags"]:
                    self.assertRegex(word, TAG)
                for field in required[entity["kind"]]:
                    self.assertIn(field, parse_data_text(entity_yaml(entity), "e")["spec"])
                self.assertNotIn((entity["kind"], meta["name"]), seen)
                seen.add((entity["kind"], meta["name"]))

    def test_only_the_kinds_published_and_no_reference_to_the_rest(self):
        found = backstage.entities(self.model, _settings(publish=("Domain", "System")))
        self.assertEqual({e["kind"] for e in found.entities}, {"Domain", "System"})
        # The owner is written still, as Backstage requires one, and said.
        self.assertTrue(any("may not have a Group for" in n for n in found.notes), found.notes)
        alone = backstage.entities(self.model, _settings(publish=("API",)))
        linked = {str(r.get("backstage_ref")).rpartition("/")[2] for r in self.model.all_of("systems")
                  if r.get("backstage_ref")}
        self.assertLessEqual({e["spec"]["system"] for e in alone.entities} - {""}, linked)

    def test_a_record_backstage_holds_under_another_name_is_not_written_twice(self):
        found = _by_name(backstage.entities(self.model, _settings()))
        self.assertNotIn(("System", "sys-statements"), found)
        self.assertNotIn(("Group", "org-scheme-connectivity"), found)
        # What it is linked to under the export's own name is the export's.
        self.assertIn(("System", "sys-auth-switch"), found)

    def test_a_reference_names_the_entity_the_record_is_linked_to(self):
        self.model.get("systems", "SYS-AUTH-SWITCH")["owner_org_id"] = "ORG-SCHEME-CONNECTIVITY"
        found = _by_name(backstage.entities(self.model, _settings()))
        self.assertEqual(found[("System", "sys-auth-switch")]["spec"]["owner"], "scheme-connectivity")
        self.model.get("org_units", "ORG-SCHEME-CONNECTIVITY")["backstage_ref"] = "group:teams/schemes"
        found = _by_name(backstage.entities(self.model, _settings()))
        self.assertEqual(found[("System", "sys-auth-switch")]["spec"]["owner"], "teams/schemes")

    def test_a_link_to_the_app_opens_the_diagram(self):
        entity = _by_name(backstage.entities(self.model, _settings(app_url="https://t.example.com/app/"),
                                             {"system-architecture"}))[("System", "sys-auth-switch")]
        self.assertEqual([l["url"] for l in entity["metadata"]["links"]],
                         ["https://t.example.com/app/#view=system-architecture&p_system=SYS-AUTH-SWITCH",
                          "https://t.example.com/app/#focus=SYS-AUTH-SWITCH&depth=1&id=SYS-AUTH-SWITCH"])

    def test_an_app_url_that_is_no_address_stops_the_export(self):
        scratch = Path(tempfile.mkdtemp(prefix=PREFIX))
        self.addCleanup(remove_scratch, scratch, PREFIX)
        (scratch / "source.yaml").write_text("tool: backstage\napp_url: terrane.example.com\n", encoding="utf-8")
        with self.assertRaisesRegex(backstage.SettingsError, "is not an address"):
            backstage.load_settings(scratch)


class TestThePages(unittest.TestCase):
    def setUp(self):
        self.model = seeded_model()
        self.views = {"system-architecture", "product-architecture"}

    def _build(self, settings=None, **given):
        return backstage.build_docs(self.model, settings or _settings(), self.views,
                                    draw=lambda model, subjects, views: ({s: "<svg/>" for s in subjects}, []), **given)

    def test_every_link_and_picture_on_a_page_is_there(self):
        docs = self._build()
        for path, text in docs.files.items():
            if not path.endswith(".md"):
                continue
            for target in re.findall(r"\]\(([^)]+)\)", text):
                if target.startswith("http"):
                    continue
                parts = path.split("/")[:-1]
                for step in target.split("/"):
                    parts = parts[:-1] if step == ".." else parts + [step]
                with self.subTest(page=path, target=target):
                    self.assertIn("/".join(parts), docs.files)
        nav = parse_data_text(docs.files["mkdocs.yml"], "mkdocs.yml")["nav"]
        for section in nav:
            held = next(iter(section.values()))
            for entry in [section] if isinstance(held, str) else held:
                self.assertIn("docs/" + next(iter(entry.values())), docs.files)

    def test_a_page_says_what_its_system_calls(self):
        text = self._build().files["docs/systems/sys-auth-switch.md"]
        self.assertIn("![Architecture of Authorization Switch](sys-auth-switch.svg)", text)
        self.assertIn("[Core Card Ledger](../systems/sys-core-ledger.md)", text)

    def test_a_name_with_markup_in_it_is_only_a_name(self):
        self.model.get("systems", "SYS-AUTH-SWITCH").update(
            name="A | B [x](javascript:alert(1)) <img>", description="# not a heading\n\n- nor a list")
        docs = self._build()
        page = docs.files["docs/systems/sys-auth-switch.md"]
        self.assertTrue(page.startswith("# A \\| B \\[x\\](javascript"), page[:60])
        self.assertNotIn("<img>", page)
        self.assertNotRegex(page, r"(?m)^# not|^- nor")

    def test_two_pictures_are_two_files(self):
        self.model.entities["systems"]["SYS-AUTH-SWITCH-SOFTWARE"] = {
            "system_id": "SYS-AUTH-SWITCH-SOFTWARE", "name": "Other"}
        self.model.entities["software_components"] = {"SWC-X": {
            "software_component_id": "SWC-X", "name": "x", "system_id": "SYS-AUTH-SWITCH"}}
        docs = backstage.build_docs(self.model, _settings(), self.views, draw=lambda model, subjects, views: (
            {**{s: s[1] for s in subjects}, ("software", "SYS-AUTH-SWITCH"): "software"}, []))
        self.assertEqual(docs.files["docs/systems/sys-auth-switch-software.svg"], "SYS-AUTH-SWITCH-SOFTWARE")
        self.assertEqual(docs.files["docs/software/sys-auth-switch.svg"], "software")

    def test_an_entity_backstage_keeps_is_given_the_lines_to_add(self):
        docs = self._build()
        self.assertIn('backstage.io/techdocs-entity-path: "/systems/sys-statements/"', docs.files["docs/annotations.md"])
        self.assertTrue(any("docs/annotations.md has them" in n for n in docs.notes), docs.notes)

    def test_an_emoji_in_a_name_is_one_character_to_mkdocs(self):
        self.assertEqual(quoted("a \U0001F600 \x85\ud800"), '"a \U0001F600 \\u0085\ufffd"')

    def test_an_address_that_is_not_a_web_one_is_no_link(self):
        self.assertEqual(docs_module._address("javascript:alert(1)"), "")
        self.assertEqual(docs_module._address("https://a/b) [x](c"), "https://a/b%29%20[x]%28c")
        self.assertEqual(docs_module._address("https://a/x|y"), "https://a/x%7Cy")

    def test_the_entities_point_at_their_pages_and_the_pages_component_is_passed_over(self):
        settings = _settings(docs_owner="ORG-SCHEME-CONNECTIVITY")
        found = backstage.with_docs(backstage.entities(self.model, settings).entities, self._build(settings),
                                    self.model, settings)
        by_name = {(e["kind"], e["metadata"]["name"]): e for e in found}
        notes = by_name[("System", "sys-auth-switch")]["metadata"]["annotations"]
        self.assertEqual(notes["backstage.io/techdocs-entity"], "component:default/terrane-architecture")
        self.assertEqual(notes["backstage.io/techdocs-entity-path"], "/systems/sys-auth-switch/")
        site = by_name[("Component", "terrane-architecture")]
        self.assertEqual(site["spec"]["owner"], "scheme-connectivity")
        catalog = backstage.Catalog(entities=[site], skipped=0, source="x")
        result = backstage.reconcile(self.model, catalog, settings)
        self.assertEqual((result.rows, result.set_aside), ([], {"Terrane's own pages": 1}))
        self.assertEqual(backstage.plan_pull(self.model, catalog, settings, {}).held, [])


def _component(name, system, **spec):
    return {"apiVersion": "backstage.io/v1alpha1", "kind": "Component", "metadata": {"name": name},
            "spec": dict({"type": "service", "owner": "org-digital", "lifecycle": "production", "system": system}, **spec)}


def _held_by(record_type_kind, name, record_id):
    return {"kind": record_type_kind, "metadata": {"name": name, "annotations": {backstage.ID_ANNOTATION: record_id}},
            "spec": {}}


class TestDependencies(unittest.TestCase):
    def setUp(self):
        self.model = copy.deepcopy(seeded_model())
        self.model.entities["software_components"] = {}
        for name in (dependencies.DEPENDS_ON, dependencies.USES):
            self.model.relations[name] = []
        self.base = [_held_by("System", "sys-cardsvc-api", "SYS-CARDSVC-API"),
                     _held_by("System", "statements", "SYS-STATEMENTS"),
                     _held_by("Group", "org-digital", "ORG-DIGITAL"),
                     _held_by("API", "oi-cardsvc-api", "OI-CARDSVC-API")]

    def _plan(self, *components):
        catalog = backstage.Catalog(entities=self.base + list(components), skipped=0, source="x")
        return backstage.plan_pull(self.model, catalog, _settings(), {})

    def test_a_pull_keeps_what_the_components_say(self):
        plan = self._plan(
            _component("a", "sys-cardsvc-api", dependsOn=["component:b", "resource:default/db"],
                       providesApis=["oi-cardsvc-api"]),
            _component("b", "statements", consumesApis=["oi-cardsvc-api", "api:default/ghost"],
                       dependencyOf=["component:a"]))
        self.assertEqual(plan.relations, {
            "software_component_depends_on": [
                {"from_software_component_id": "SWC-A", "to_software_component_id": "SWC-B"}],
            "software_component_uses_interface": [
                {"software_component_id": "SWC-A", "offered_interface_id": "OI-CARDSVC-API", "part": "Provides"},
                {"software_component_id": "SWC-B", "offered_interface_id": "OI-CARDSVC-API", "part": "Consumes"}]})
        self.assertTrue(any("api:default/ghost" in n for n in plan.notes), plan.notes)
        self.assertTrue(any("resource:default/db" in n for n in plan.notes), plan.notes)

    def test_a_held_component_keeps_its_rows_and_a_hand_written_row_is_not_said_twice(self):
        for name in ("A", "B", "C"):
            self.model.entities["software_components"]["SWC-" + name] = {
                "software_component_id": "SWC-" + name, "name": name, "status": "Active", "system_id": "SYS-CARDSVC-API",
                "owner_org_id": "ORG-DIGITAL", "backstage_ref": "component:default/" + name.lower()}
        depends = [{"from_software_component_id": "SWC-A", "to_software_component_id": "SWC-B",
                    "_source": "x/10_MODEL/relations/backstage.yaml"},
                   {"from_software_component_id": "SWC-B", "to_software_component_id": "SWC-C",
                    "_source": "x/10_MODEL/relations/by_hand.yaml"}]
        self.model.relations[dependencies.DEPENDS_ON] = depends
        plan = self._plan(_component("a", "nowhere"), _component("b", "sys-cardsvc-api", dependsOn=["component:c"]),
                          _component("c", "sys-cardsvc-api"))
        self.assertEqual([h.entity_ref for h in plan.held], ["component:default/a"])
        self.assertEqual(plan.relations[dependencies.DEPENDS_ON],
                         [{"from_software_component_id": "SWC-A", "to_software_component_id": "SWC-B"}])

    def _recorded(self, *names, namespace="default"):
        for name in names:
            self.model.entities["software_components"]["SWC-" + name] = {
                "software_component_id": "SWC-" + name, "name": name, "status": "Active", "system_id": "SYS-CARDSVC-API",
                "owner_org_id": "ORG-DIGITAL", "backstage_ref": "component:%s/%s" % (namespace, name.lower())}

    def _in_the_file(self, *pairs):
        self.model.relations[dependencies.DEPENDS_ON] = [
            {"from_software_component_id": "SWC-" + a, "to_software_component_id": "SWC-" + b,
             "_source": "x/10_MODEL/relations/backstage.yaml"} for a, b in pairs]

    def _pairs(self, plan):
        return [(r["from_software_component_id"][4:], r["to_software_component_id"][4:])
                for r in plan.relations[dependencies.DEPENDS_ON]]

    def test_a_catalog_without_its_apis_forgets_no_api(self):
        self._recorded("A")
        self.base = [e for e in self.base if e["kind"] != "API"]
        row = {"software_component_id": "SWC-A", "offered_interface_id": "OI-CARDSVC-API", "part": "Provides"}
        self.model.relations[dependencies.USES] = [dict(row, _source="x/10_MODEL/relations/backstage.yaml")]
        component = _component("a", "sys-cardsvc-api", providesApis=["oi-cardsvc-api"])
        # By the link the model's record carries, and, with none, by the row.
        for ref in ("api:default/oi-cardsvc-api", ""):
            self.model.get("offered_interfaces", "OI-CARDSVC-API")["backstage_ref"] = ref
            self.assertEqual(self._plan(component).relations[dependencies.USES], [row], ref)

    def test_a_contested_component_and_one_named_from_the_other_end_keep_their_rows(self):
        self._recorded("A", "B", "C")
        self._in_the_file(("A", "B"), ("C", "B"))
        twice = _component("a-again", "sys-cardsvc-api")
        for e in (twice, first := _component("a", "sys-cardsvc-api")):
            e["metadata"]["annotations"] = {backstage.ID_ANNOTATION: "SWC-A"}
        said_backwards = _component("b", "sys-cardsvc-api", dependencyOf=["component:c"], lifecycle="")
        plan = self._plan(first, twice, said_backwards, _component("c", "sys-cardsvc-api"))
        self.assertEqual(len(plan.held), 3, plan.held)
        self.assertEqual(self._pairs(plan), [("A", "B"), ("C", "B")])

    def test_another_namespace_is_reached_and_left_alone(self):
        self._recorded("LEDGER", "CLIENT", namespace="payments")
        self._in_the_file(("CLIENT", "LEDGER"))
        plan = self._plan(_component("a", "sys-cardsvc-api", dependsOn=["component:payments/ledger"]))
        self.assertEqual(self._pairs(plan), [("A", "LEDGER"), ("CLIENT", "LEDGER")])

    def test_a_catalog_with_no_component_leaves_the_file_alone(self):
        self.assertIsNone(self._plan().relations)

    def test_the_report_names_a_pair_of_systems_the_model_does_not_join(self):
        catalog = backstage.Catalog(entities=self.base + [
            _component("a", "sys-cardsvc-api"),
            _component("b", "statements", dependsOn=["component:a"], consumesApis=["oi-cardsvc-api"])],
            skipped=0, source="x")

        def missing():
            return [r for r in backstage.reconcile(self.model, catalog, _settings()).rows
                    if r.category == "CONNECTION_MISSING"]

        rows = missing()
        self.assertEqual([(r.record_id, r.backstage_value) for r in rows],
                         [("SYS-STATEMENTS;SYS-CARDSVC-API", "b depends on a; b consumes oi-cardsvc-api")])
        # Either way round is a connection, and a retired one is none.
        record = {"interface_id": "INT-X", "source_system_id": "SYS-CARDSVC-API", "target_system_id": "SYS-STATEMENTS",
                  "status": "Retired"}
        self.model.entities["interfaces"]["INT-X"] = record
        self.assertEqual(len(missing()), 1)
        record["status"] = "Active"
        self.assertEqual(missing(), [])

    def test_impact_reaches_through_the_software(self):
        for name, system in (("A", "SYS-CARDSVC-API"), ("B", "SYS-STATEMENTS")):
            self.model.entities["software_components"]["SWC-" + name] = {
                "software_component_id": "SWC-" + name, "name": name, "system_id": system}
        self.model.relations[dependencies.DEPENDS_ON] = [
            {"from_software_component_id": "SWC-B", "to_software_component_id": "SWC-A"}]
        reached = {h.entity_id: h.distance for h in impact.analyze(self.model, "SWC-A").downstream}
        self.assertEqual((reached["SWC-B"], reached["SYS-STATEMENTS"], reached["SYS-CARDSVC-API"]), (1, 2, 1))


class TestThePullsFile(unittest.TestCase):
    def test_it_is_written_once_and_read_back(self):
        with Sandbox(seed=True) as root:
            catalog = REPO / "60_SOURCES" / "backstage" / "sample_catalog.json"
            path = root / dependencies.RELATIONS_FILE

            def pull():
                out = io.StringIO()
                with redirect_stdout(out):
                    self.assertEqual(cli.main(["--root", str(root), "backstage", "pull", "--catalog", str(catalog)]), 0)
                return out.getvalue()

            pull()
            before = path.read_text(encoding="utf-8") if path.exists() else ""
            self.assertIn("0 file(s) written", pull())
            self.assertEqual(path.read_text(encoding="utf-8") if path.exists() else "", before)
            rows = load_model(root).relation_rows(dependencies.DEPENDS_ON)
            self.assertIn(("SWC-STATEMENT-RENDERER", "SWC-CARD-SERVICING-SERVICE"),
                          {(r["from_software_component_id"], r["to_software_component_id"]) for r in rows})


    def test_somebody_elses_file_of_that_name_is_not_written_over(self):
        theirs = "# ours\nproduct_includes_system: []\n"
        for text, words in ((theirs, "a pull did not write it"),
                            (dependencies.relations_text({}) + theirs, "it also holds product_includes_system")):
            with Sandbox(seed=True) as root, self.subTest(words=words):
                # The seed's own rows would leave the pull nothing to write.
                seeded = root / "10_MODEL" / "relations" / "imported_relations.yaml"
                rows = seeded.read_text(encoding="utf-8")
                kept = re.sub(r"(?m)^software_component_\w+:\n(?:[ -].*\n)*", "", rows)
                self.assertNotEqual(kept, rows)
                seeded.write_text(kept, encoding="utf-8")
                path = root / dependencies.RELATIONS_FILE
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
                out = io.StringIO()
                with redirect_stdout(out):
                    cli.main(["--root", str(root), "backstage", "pull", "--catalog",
                              str(REPO / "60_SOURCES" / "backstage" / "sample_catalog.json")])
                self.assertIn(words, out.getvalue())
                self.assertEqual(path.read_text(encoding="utf-8"), text)


class TestTheCheck(unittest.TestCase):
    def setUp(self):
        self.model = seeded_model()

    def _said(self, *entities):
        return [(s.level, s.message) for s in backstage.check(self.model, _settings(), {"f.yaml": list(entities)})]

    def test_a_good_component_is_silent(self):
        self.assertEqual(self._said(_component("a", "sys-cardsvc-api")), [])

    def test_a_system_the_model_lacks_is_an_error_with_the_one_meant(self):
        said = self._said(_component("a", "statement-generatoin"))
        self.assertEqual([level for level, _m in said], ["error"])
        self.assertIn("did you mean statement-generation (Statement Generation)?", said[0][1])
        # The export's own name for a system Backstage holds under another
        # is a reference to nothing there.
        self.assertEqual([level for level, _m in self._said(_component("a", "sys-statements"))], ["error"])

    def test_each_thing_a_pull_would_hold_back_is_an_error(self):
        for change, words in (({"system": ""}, "names no system"), ({"owner": ""}, "names no owner"),
                              ({"lifecycle": "live"}, "is none the estate reads"), ({"lifecycle": ""}, "no lifecycle"),
                              ({"owner": "user:default/ann"}, "owned by a User"),
                              ({"dependsOn": ["other"]}, "without its kind")):
            with self.subTest(change=change):
                entity = _component("a", "sys-cardsvc-api")
                entity["spec"].update(change)
                said = self._said(entity)
                self.assertEqual([level for level, _m in said], ["error"], said)
                self.assertIn(words, said[0][1])

    def test_a_system_in_the_same_file_is_read_by_its_annotation_and_its_title(self):
        claimed = _held_by("System", "card-core", "SYS-AUTH-SWITCH")
        titled = {"kind": "System", "metadata": {"name": "zz", "title": "Authorization Switch"}, "spec": {}}
        for system in (claimed, titled):
            self.assertEqual(self._said(system, _component("a", system["metadata"]["name"])), [])

    def test_a_short_backstage_ref_is_read_whole(self):
        self.model.get("systems", "SYS-AUTH-SWITCH")["backstage_ref"] = "cards"
        self.assertEqual(self._said(_component("a", "cards")), [])

    def test_what_backstage_refuses_is_an_error_however_it_is_written(self):
        entity = dict(_component("a", ""), kind="component")
        self.assertEqual([m.split(",")[0] for _l, m in self._said(entity)],
                         ["Its kind is written component", "It names no system (spec.system)"])
        for change, words in (({"dependsOn": "other"}, "without its kind"),
                              ({"owner": "component:default/x"}, "is a component, and a Group")):
            entity = _component("a", "sys-cardsvc-api")
            entity["spec"].update(change)
            self.assertEqual([(l, words in m) for l, m in self._said(entity)], [("error", True)], change)

    def test_an_unknown_team_and_an_unrecorded_connection_are_warnings(self):
        said = self._said(_component("a", "statement-generation", owner="new-squad", consumesApis=["oi-cardsvc-api"]))
        self.assertEqual([level for level, _m in said], ["warn", "warn"], said)
        self.assertIn("no connection between them", said[1][1])

    def test_the_command_reads_several_documents_and_its_exit_says_which(self):
        scratch = Path(tempfile.mkdtemp(prefix=PREFIX))
        self.addCleanup(remove_scratch, scratch, PREFIX)
        good, bad, none = scratch / "good.yaml", scratch / "bad.yaml", scratch / "none.yaml"
        good.write_text("# ours\n---\n" + "\n--- # next\n".join(
            entity_yaml(_component(n, "sys-cardsvc-api")) for n in ("a", "b")) + "\n", encoding="utf-8")
        bad.write_text(entity_yaml(_component("a", "nowhere-at-all")), encoding="utf-8")
        none.write_text("kind: Component\n", encoding="utf-8")
        with Sandbox(seed=True) as root:
            for path, code, words in ((good, 0, "2 entities checked"), (bad, 1, "is not in the model"),
                                      (none, 2, "is no Backstage entity")):
                out, err = io.StringIO(), io.StringIO()
                with self.subTest(path=path.name), redirect_stdout(out), redirect_stderr(err):
                    self.assertEqual(cli.main(["--root", str(root), "backstage", "check", str(path)]), code)
                self.assertIn(words, out.getvalue() + err.getvalue())


class TestTheSoftwarePicture(unittest.TestCase):
    def test_an_api_is_joined_once_to_the_system_that_offers_it(self):
        from terrane.query import bind, resolve

        model = seeded_model()
        view = next(v for v in seeded_views() if v.view_id == "system-software-components")
        drawn = resolve(model, bind(view, {"system": "SYS-CARDSVC-WEB"}))
        api = [e for e in drawn.edges if "OI-CARDSVC-API" in (e.source, e.target) and e.kind in ("offers", "system_id")]
        self.assertEqual([e.kind for e in api], ["offers"])
        self.assertIn("SYS-CARDSVC-WEB", {e.target for e in drawn.edges if e.kind == "system_id"})


if __name__ == "__main__":
    unittest.main()
