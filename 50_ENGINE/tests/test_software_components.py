"""Tests for software components: the record kind a Backstage Component comes
in as, under the system it is part of and the team that owns it.

The kind is an extension, and `backstage_ref` is the link from a record to
the Backstage entity it stands for, on every kind a catalog has one of. What
is checked here is the contract, and that a record of the kind loads and is
held to its references like any other.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import levels, model as model_module, validate  # noqa: E402
from terrane.draw.shapes import edge_word  # noqa: E402
from terrane.query import bind, load_views, render_targets, resolve  # noqa: E402
from terrane.schema import ENTITY_TYPES, field_map  # noqa: E402

from _fixture import Sandbox  # noqa: E402


class TestTheKind(unittest.TestCase):
    def test_it_is_an_extension_kind_under_a_system_and_an_owner(self):
        kind = ENTITY_TYPES["software_components"]
        self.assertEqual((kind.pk, kind.folder, kind.label, kind.extension),
                         ("software_component_id", "software_components", "software component", True))
        fields = field_map(kind)
        self.assertEqual((fields["system_id"].required, fields["system_id"].ref), (True, "systems"))
        self.assertEqual((fields["owner_org_id"].required, fields["owner_org_id"].ref), (True, "org_units"))
        for name in ("software_type", "repository_url", "catalog_url", "backstage_ref"):
            self.assertIn(name, fields)

    def test_backstage_ref_is_an_extension_field_on_every_linked_kind(self):
        for name in ("systems", "org_units", "products", "offered_interfaces", "interfaces", "software_components"):
            with self.subTest(kind=name):
                self.assertTrue(field_map(ENTITY_TYPES[name])["backstage_ref"].extension)

    def test_its_ids_start_swc(self):
        self.assertEqual(validate.ID_PREFIXES["software_components"], "SWC-")


#: A software component as a pull would write it, under a system and a team
#: the seed has. The system is filled in per test.
PROBE = """software_component_id: SWC-PROBE
name: Probe service
status: Active
source: Backstage
backstage_ref: component:default/probe
system_id: %s
owner_org_id: ORG-COMPLIANCE
software_type: service
repository_url: https://github.com/example/probe
"""


class TestARecordOfTheKind(unittest.TestCase):
    """A record written into a seeded sandbox's own model, never the repository's."""

    def _report(self, root: Path, system_id: str):
        folder = root / "10_MODEL" / "software_components"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "SWC-PROBE.yaml").write_text(PROBE % system_id, encoding="utf-8", newline="\n")
        model = model_module.load(root)
        return model, validate.run(model, load_views(root / "30_VIEWS"))

    def test_it_loads_and_validates_with_no_new_error(self):
        with Sandbox(seed=True) as root:
            before = validate.run(model_module.load(root), load_views(root / "30_VIEWS"))
            model, report = self._report(root, "SYS-AML")
            record = model.get("software_components", "SWC-PROBE")
            self.assertIsNotNone(record)
            self.assertEqual((record["system_id"], record["owner_org_id"]), ("SYS-AML", "ORG-COMPLIANCE"))
            self.assertEqual(sorted(f.format() for f in report.errors),
                             sorted(f.format() for f in before.errors))

    def test_naming_a_system_that_does_not_exist_is_an_error(self):
        with Sandbox(seed=True) as root:
            _, report = self._report(root, "SYS-NOT-THERE")
            dangling = [f for f in report.errors if f.code == "ref.dangling" and "SWC-PROBE" in f.message]
            self.assertEqual(len(dangling), 1, [f.format() for f in report.errors])
            self.assertIn("software component SWC-PROBE.system_id", dangling[0].message)


#: Three software components for the view's tests: two under one system
#: with different owning teams, one under another system.
THREE = (
    ("SWC-PROBE-A", "SYS-AML", "ORG-COMPLIANCE"),
    ("SWC-PROBE-B", "SYS-AML", "ORG-APPDEV"),
    ("SWC-PROBE-C", "SYS-OTHER", "ORG-COMPLIANCE"),
)
VIEW = "system-software-components"


class TestTheViewOfASystemsSoftwareComponents(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.box = Sandbox(seed=True)
        cls.root = cls.box.__enter__()
        seeded = model_module.load(cls.root)
        cls.other = next(s["system_id"] for s in seeded.all_of("systems") if s["system_id"] != "SYS-AML")
        folder = cls.root / "10_MODEL" / "software_components"
        folder.mkdir(parents=True, exist_ok=True)
        for swc, system, owner in THREE:
            text = PROBE.replace("SWC-PROBE", swc, 1).replace("component:default/probe", "component:default/" + swc.lower())
            text = text.replace("system_id: %s", "system_id: " + (cls.other if system == "SYS-OTHER" else system))
            text = text.replace("owner_org_id: ORG-COMPLIANCE", "owner_org_id: " + owner)
            (folder / (swc + ".yaml")).write_text(text, encoding="utf-8", newline="\n")
        cls.model = model_module.load(cls.root)
        cls.views = load_views(cls.root / "30_VIEWS")
        cls.by_id = {v.view_id: v for v in cls.views}

    @classmethod
    def tearDownClass(cls) -> None:
        cls.box.__exit__(None, None, None)

    def _graph(self, system: str):
        self.assertIn(VIEW, self.by_id)
        return resolve(self.model, bind(self.by_id[VIEW], {"system": system}, self.model))

    @staticmethod
    def _ids(graph, kind: str):
        return {n.key for n in graph.nodes if n.entity_type == kind}

    def test_it_draws_the_system_and_only_its_software_components(self):
        graph = self._graph("SYS-AML")
        self.assertEqual(self._ids(graph, "software_components"), {"SWC-PROBE-A", "SWC-PROBE-B"})
        self.assertIn("SYS-AML", self._ids(graph, "systems"))

    def test_they_are_grouped_by_owning_team(self):
        graph = self._graph("SYS-AML")
        group_of = {n.key: n.groups for n in graph.nodes if n.entity_type == "software_components"}
        self.assertEqual(len({g for g in group_of.values()}), 2, group_of)
        names = {self.model.get("org_units", o)["name"] for o in ("ORG-COMPLIANCE", "ORG-APPDEV")}
        self.assertEqual({g[0] for g in group_of.values()}, names)

    def test_a_system_with_none_draws_the_system_alone(self):
        graph = self._graph(self.other)
        self.assertEqual(self._ids(graph, "software_components"), {"SWC-PROBE-C"})
        empty = next(s["system_id"] for s in self.model.all_of("systems")
                     if s["system_id"] not in (self.other, "SYS-AML"))
        graph = self._graph(empty)
        self.assertEqual(self._ids(graph, "software_components"), set())
        self.assertEqual(self._ids(graph, "systems"), {empty})

    def _empty(self) -> str:
        """A system only an offered interface names: `system_id` alone would
        answer for it, and it has no software component."""
        named = {r["system_id"] for r in self.model.all_of("software_components")}
        return next(r["system_id"] for r in self.model.all_of("offered_interfaces") if r["system_id"] not in named)

    def test_it_is_drawn_for_the_systems_a_software_component_names(self):
        named = {r["system_id"] for r in self.model.all_of("software_components")}
        self.assertEqual({value for _p, value in render_targets(self.model, self.by_id[VIEW])}, named)

    def test_a_system_with_none_is_not_offered_it(self):
        empty = self._empty()
        about = next(g for g in levels.diagrams_of(self.model, self.views, empty) if g["kind"] == "about")
        self.assertNotIn(VIEW, [i["viewId"] for i in about["items"]])
        self.assertIn("system-architecture", [i["viewId"] for i in about["items"]])
        view = self.by_id["system-architecture"]
        tabs = lambda system: [t["viewId"] for t in levels.across(self.model, self.views, view, {"system": system})]
        self.assertNotIn(VIEW, tabs(empty))
        self.assertIn(VIEW, tabs("SYS-AML"))
        # The one on screen is always among its own tabs.
        own = levels.across(self.model, self.views, self.by_id[VIEW], {"system": empty})
        self.assertEqual([t["viewId"] for t in own if t["current"]], [VIEW])

    def test_its_lines_are_called_part_of_in_the_legend(self):
        self.assertEqual(edge_word("system_id"), "part of")

    def test_a_system_box_offers_it_with_no_change_to_levels(self):
        groups = levels.diagrams_of(self.model, self.views, "SYS-AML")
        about = next(g for g in groups if g["kind"] == "about")
        self.assertIn(VIEW, [i["viewId"] for i in about["items"]])

    def test_a_software_component_offers_its_system(self):
        groups = levels.diagrams_of(self.model, self.views, "SWC-PROBE-A")
        above = [g for g in groups if g["kind"] == "contains" and g["subject"] == "SYS-AML"]
        self.assertEqual(len(above), 1, [(g["kind"], g["head"]) for g in groups])
        self.assertEqual(above[0]["head"], "Its system")
        self.assertIn(VIEW, [i["viewId"] for i in above[0]["items"]])


if __name__ == "__main__":
    unittest.main()
