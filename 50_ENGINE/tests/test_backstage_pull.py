"""The plan a Backstage pull makes: what it adds, links, updates, retires and
holds back, decided from the model, the catalog and the settings alone; and
the command that shows the plan and writes it.

`TestThePlan` asserts on the plan and nothing else: the plan writes nothing.
The model is the seeded sandbox's, copied per test, and a test that needs
software components puts them in its own copy, so no test sees another's
records. `TestTheCommand` drives `terrane backstage pull` against a seeded
sandbox of its own per test, and asserts on the files and the printed lines.
"""

from __future__ import annotations

import copy
import io
import json
import os
import shutil
import stat
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fixture import REPO, Sandbox, remove_scratch, seeded_model, teardown_shared  # noqa: E402

from terrane import backstage, cli  # noqa: E402
from terrane.backstage import pull  # noqa: E402
from terrane.match import normalize  # noqa: E402
from terrane.model import load as load_model  # noqa: E402

#: The System and the Group a Component names unless a test says otherwise.
SYSTEM = "the-system"
OWNER = "payments-team"


def tearDownModule():  # noqa: N802
    teardown_shared()


def _entity(kind, name, title=None, annotations=None, namespace=None, **spec):
    meta = {"name": name}
    if title is not None:
        meta["title"] = title
    if annotations:
        meta["annotations"] = dict(annotations)
    if namespace is not None:
        meta["namespace"] = namespace
    return {"apiVersion": "backstage.io/v1alpha1", "kind": kind, "metadata": meta, "spec": spec}


class TestThePlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = seeded_model()
        cls.settings = backstage.Settings("default", dict(backstage.DEFAULT_LIFECYCLES),
                                          ("Group", "Domain", "System", "API"), "")
        cls.shipped_sot = backstage.load_field_sot(REPO / "60_SOURCES" / "backstage" / "field_sot.yaml")
        counts = {}
        for kind in ("systems", "org_units"):
            for r in cls.seed.all_of(kind):
                key = (kind, normalize(r["name"]))
                counts[key] = counts.get(key, 0) + 1
        # Names only one record has, so a name pass cannot land elsewhere.
        cls.unique_systems = [s for s in cls.seed.all_of("systems") if counts[("systems", normalize(s["name"]))] == 1]
        cls.unique_orgs = [o for o in cls.seed.all_of("org_units") if counts[("org_units", normalize(o["name"]))] == 1]
        system = next(s for s in cls.unique_systems if cls.seed.get("org_units", str(s.get("owner_org_id") or "")))
        cls.system_id = system["system_id"]
        cls.org_id = system["owner_org_id"]
        cls.other_org_id = next(o["org_unit_id"] for o in cls.unique_orgs if o["org_unit_id"] != cls.org_id)

    def setUp(self):
        self.model = copy.deepcopy(self.seed)
        # The seed holds the sample's pulled software components; a test of
        # the plan starts from none, so what it counts and retires is its own.
        self.model.entities["software_components"] = {}

    # -- the catalog ----------------------------------------------------

    @staticmethod
    def _component(name, system=SYSTEM, owner=OWNER, lifecycle="production", title=None, type=None,
                   namespace=None, **annotations):
        spec = {}
        if type is not None:
            spec["type"] = type
        for key, value in (("owner", owner), ("lifecycle", lifecycle), ("system", system)):
            if value:
                spec[key] = value
        return _entity("Component", name, title=title, annotations=annotations, namespace=namespace, **spec)

    @staticmethod
    def _system(record_id, name=SYSTEM):
        return _entity("System", name, annotations={backstage.ID_ANNOTATION: record_id})

    @staticmethod
    def _group(name, link=None, title=None):
        return _entity("Group", name, title=title,
                       annotations={backstage.ID_ANNOTATION: link} if link else None, type="team")

    def _linked(self, *entities):
        """The catalog with the System and the owning Group both linked."""
        return [self._system(self.system_id), self._group(OWNER, link=self.org_id), *entities]

    # -- the model ------------------------------------------------------

    def _swc(self, record_id, ref, name="Payments API", status="Active", system=None, owner=None, **more):
        """A software component as a pull writes it, into this test's copy."""
        record = {"software_component_id": record_id, "name": name, "status": status, "source": "Backstage",
                  "backstage_ref": ref, "system_id": system or self.system_id, "owner_org_id": owner or self.org_id,
                  "software_type": "service", **more}
        self.model.entities.setdefault("software_components", {})[record_id] = record
        return record

    def _plan(self, entities, field_sot=None):
        catalog = backstage.Catalog(entities=list(entities), skipped=0, source="test")
        return pull.plan_pull(self.model, catalog, self.settings,
                              self.shipped_sot if field_sot is None else field_sot)

    def _only(self, items):
        self.assertEqual(len(items), 1, items)
        return items[0]

    # -- adds -----------------------------------------------------------

    def test_a_component_of_a_linked_system_is_added_with_every_field(self):
        plan = self._plan([self._system(self.system_id), self._group("payments-team", link=self.org_id),
                           self._component("payments-api", title="Payments API", lifecycle="production", type="service",
                                           **{"backstage.io/source-location": "url:https://git.example.com/pay/api",
                                              "backstage.io/view-url": "https://backstage.example.com/catalog/default/component/payments-api"})])
        add = self._only(plan.adds)
        self.assertEqual(add.record_id, "SWC-PAYMENTS-API")
        self.assertEqual(add.values, {
            "name": "Payments API", "status": "Active", "source": "Backstage",
            "backstage_ref": "component:default/payments-api", "system_id": self.system_id,
            "owner_org_id": self.org_id, "software_type": "service",
            "repository_url": "https://git.example.com/pay/api",
            "catalog_url": "https://backstage.example.com/catalog/default/component/payments-api"})

    def test_the_repository_is_built_from_the_project_slug_when_no_location_is_given(self):
        self.assertEqual(pull.repository_url(self._component("x", **{"github.com/project-slug": "acme/pay"})),
                         "https://github.com/acme/pay")
        self.assertEqual(pull.repository_url(self._component("x")), "")

    def test_a_description_is_written_only_when_backstage_has_one(self):
        described = self._component("payments-api", title="Payments API")
        described["metadata"]["description"] = "Takes payments."
        add = self._only(self._plan(self._linked(described)).adds)
        self.assertEqual(add.values["description"], "Takes payments.")
        bare = self._only(self._plan(self._linked(self._component("payments-api"))).adds)
        # No title: the name is the entity's own. Nothing empty is written.
        self.assertEqual(bare.values["name"], "payments-api")
        self.assertNotIn("description", bare.values)
        self.assertNotIn("repository_url", bare.values)
        self.assertNotIn("software_type", bare.values)

    def test_ids_are_the_name_upper_cased_with_runs_of_other_characters_as_one_dash(self):
        self.assertEqual(pull.software_component_id("payments-api"), "SWC-PAYMENTS-API")
        self.assertEqual(pull.software_component_id("pay.ments__api"), "SWC-PAY-MENTS-API")
        self.assertEqual(pull.org_unit_id("payments-team"), "ORG-PAYMENTS-TEAM")

    # -- held back ------------------------------------------------------

    def _held(self, *components, field_sot=None):
        plan = self._plan(self._linked(*components), field_sot)
        self.assertEqual(plan.adds, [])
        return self._only(plan.held)

    def test_a_component_with_no_system_is_held(self):
        held = self._held(self._component("payments-api", system=""))
        self.assertEqual(held.entity_ref, "component:default/payments-api")
        self.assertIn("spec.system", held.reason)

    def test_a_component_of_a_system_the_model_does_not_link_is_held(self):
        held = self._held(_entity("System", "zz-unlinked-system"),
                          self._component("payments-api", system="zz-unlinked-system"))
        self.assertEqual(held.entity_ref, "component:default/payments-api")
        self.assertIn("system:default/zz-unlinked-system", held.reason)
        self.assertIn("linked to no system in the model", held.reason)

    def test_a_lifecycle_word_with_no_entry_is_held(self):
        held = self._held(self._component("payments-api", lifecycle="sunsetting"))
        self.assertIn('"sunsetting"', held.reason)
        self.assertIn("lifecycles", held.reason)

    def test_an_owner_that_names_no_group_is_held(self):
        held = self._held(self._component("payments-api", owner="nobody-team"))
        self.assertIn("group:default/nobody-team", held.reason)
        self.assertIn("no Group in the catalog", held.reason)

    def test_an_owner_that_is_a_user_is_held(self):
        held = self._held(_entity("User", "jo"), self._component("payments-api", owner="user:jo"))
        self.assertIn("User", held.reason)
        self.assertIn("user:default/jo", held.reason)

    # -- owning teams ---------------------------------------------------

    def _unlinked_group(self, name):
        group = self._group(name)
        found = backstage.links(self.model, backstage.Catalog([group], 0, "test"), self.settings)
        ref = backstage.entity_ref(group)
        # The premise: the matcher neither links it nor offers a candidate.
        self.assertEqual((ref in found.linked, ref in found.candidates, ref in found.ambiguous),
                         (False, False, False))
        return group

    def test_an_owning_group_no_org_unit_links_to_is_added(self):
        group = self._unlinked_group("zebra-crossing-guild")
        plan = self._plan([self._system(self.system_id), group,
                           self._component("payments-api", owner="zebra-crossing-guild")])
        self.assertEqual([(a.record_type, a.record_id) for a in plan.adds],
                         [("org_units", "ORG-ZEBRA-CROSSING-GUILD"), ("software_components", "SWC-PAYMENTS-API")])
        org = plan.adds[0]
        self.assertEqual(org.values, {"name": "zebra-crossing-guild", "status": "Active", "source": "Backstage",
                                      "backstage_ref": "group:default/zebra-crossing-guild"})
        self.assertEqual(org.entity_ref, "group:default/zebra-crossing-guild")
        self.assertEqual(plan.adds[1].values["owner_org_id"], "ORG-ZEBRA-CROSSING-GUILD")

    def test_a_group_that_owns_nothing_brought_in_is_not_added(self):
        quiet = self._unlinked_group("quiet-guild")
        stuck = self._unlinked_group("stuck-guild")
        plan = self._plan([self._system(self.system_id), quiet, stuck,
                           self._component("payments-api", owner="stuck-guild", lifecycle="sunsetting")])
        self.assertEqual(plan.adds, [])
        self.assertEqual([h.entity_ref for h in plan.held], ["component:default/payments-api"])

    def _candidate_group(self):
        """A Group whose title is an org unit's name one letter short: close
        enough for pass 4 to offer it, not the name after normalizing."""
        names = {normalize(o["name"]) for o in self.model.all_of("org_units")}
        for org in self.unique_orgs:
            title = org["name"][:-1]
            if normalize(title) in names:
                continue
            group = self._group("near-team", title=title)
            found = backstage.links(self.model, backstage.Catalog([group], 0, "test"), self.settings)
            if found.candidates.get(backstage.entity_ref(group)) == ("org_units", org["org_unit_id"]):
                return group, org["org_unit_id"]
        self.fail("no org unit name in the seed gives a candidate one letter short")

    def test_a_group_that_is_only_a_candidate_adds_nothing_and_holds_its_components(self):
        group, org_id = self._candidate_group()
        plan = self._plan([self._system(self.system_id), group,
                           self._component("payments-api", owner="near-team")])
        self.assertEqual(plan.adds, [])
        held = self._only(plan.held)
        self.assertIn(org_id, held.reason)
        self.assertIn("backstage_ref: group:default/near-team", held.reason)

    # -- links ----------------------------------------------------------

    def test_a_record_linked_by_name_gets_a_link(self):
        org = self.unique_orgs[0]
        plan = self._plan([self._group("by-name-team", title=org["name"])])
        self.assertEqual(plan.links, [pull.Link("org_units", org["org_unit_id"], "group:default/by-name-team", "name")])

    def test_a_record_already_carrying_the_ref_gets_none(self):
        org = self.model.get("org_units", self.unique_orgs[0]["org_unit_id"])
        org["backstage_ref"] = "group:default/by-ref-team"
        plan = self._plan([self._group("by-ref-team", title=org["name"])])
        self.assertEqual(plan.links, [])

    # -- updates on the model's own kinds -------------------------------

    def _system_owned_elsewhere(self):
        system = self._system(self.system_id)
        system["spec"]["owner"] = "other-team"
        return [system, self._group("other-team", link=self.other_org_id)]

    def test_a_systems_owner_is_updated_only_when_field_sot_gives_it_to_backstage(self):
        sot = copy.deepcopy(self.shipped_sot)
        sot["systems"]["owner_org_id"] = "backstage"
        plan = self._plan(self._system_owned_elsewhere(), sot)
        self.assertEqual(plan.updates, [pull.Update("systems", self.system_id, "owner_org_id",
                                                    self.org_id, self.other_org_id)])

    def test_the_shipped_field_file_gives_backstage_no_update(self):
        self.assertEqual(self.shipped_sot["systems"]["owner_org_id"], "model")
        self.assertEqual(self._plan(self._system_owned_elsewhere()).updates, [])

    # -- a software component already in the model ----------------------

    def test_a_record_written_as_the_add_writes_it_plans_nothing(self):
        # Run twice on one catalog, the second pull writes no file: the
        # first wrote the software component and linked the System and the
        # Group it named.
        self._swc("SWC-PAYMENTS-API", "component:default/payments-api")
        self.model.get("systems", self.system_id)["backstage_ref"] = "system:default/" + SYSTEM
        self.model.get("org_units", self.org_id)["backstage_ref"] = "group:default/" + OWNER
        plan = self._plan(self._linked(self._component("payments-api", title="Payments API", type="service")))
        self.assertEqual((plan.adds, plan.links, plan.updates, plan.retires, plan.held), ([], [], [], [], []))

    def test_a_description_wrapped_in_backstage_is_compared_as_its_file_holds_it(self):
        # A pull writes text on one line; compared raw, the wrapped one was
        # an update on every pull, its file already saying it.
        self._swc("SWC-PAYMENTS-API", "component:default/payments-api", description="Takes card payments, wrapped.")
        component = self._component("payments-api", title="Payments API", type="service")
        component["metadata"]["description"] = "Takes card payments,\n  wrapped.\n"
        self.assertEqual(self._plan(self._linked(component)).updates, [])
        self.assertEqual(self._only(self._plan(self._linked(self._component("other-api", title="Other  API"))).adds)
                         .values["name"], "Other API")

    def test_a_field_backstage_changed_is_updated_on_a_software_component(self):
        self._swc("SWC-PAYMENTS-API", "component:default/payments-api", name="Old name")
        plan = self._plan(self._linked(self._component("payments-api", title="Payments API", type="service")))
        self.assertEqual(plan.updates, [pull.Update("software_components", "SWC-PAYMENTS-API", "name",
                                                    "Old name", "Payments API")])

    # -- retirement -----------------------------------------------------

    def _ten(self):
        for i in range(10):
            self._swc("SWC-A%d" % i, "component:default/a%d" % i, name="A%d" % i)

    def _present(self, n):
        return self._linked(*(self._component("a%d" % i, title="A%d" % i, type="service") for i in range(n)))

    def test_a_software_component_whose_component_is_gone_is_retired(self):
        self._swc("SWC-GONE", "component:default/gone", name="Gone")
        plan = self._plan(self._linked(self._component("payments-api")))
        self.assertEqual(plan.retires, [pull.Retire("SWC-GONE", "component:default/gone")])
        self.assertEqual(plan.retire_of, (1, 1))

    def test_one_in_another_namespace_is_not_retired(self):
        self._swc("SWC-ELSEWHERE", "component:other/elsewhere", name="Elsewhere")
        plan = self._plan(self._linked(self._component("payments-api")))
        self.assertEqual(plan.retires, [])

    def test_a_catalog_with_no_component_retires_nothing_and_says_so(self):
        self._swc("SWC-GONE", "component:default/gone", name="Gone")
        plan = self._plan(self._linked())
        self.assertEqual(plan.retires, [])
        self.assertIn("The catalog holds no Component, so nothing is retired.", plan.notes)
        self.assertEqual(plan.retire_of, (0, 1))
        self.assertFalse(plan.needs_confirm)

    def test_three_of_ten_needs_confirming_and_says_how_many_of_how_many(self):
        self._ten()
        plan = self._plan(self._present(7))
        self.assertEqual([r.record_id for r in plan.retires], ["SWC-A7", "SWC-A8", "SWC-A9"])
        self.assertEqual(plan.retire_of, (3, 10))
        self.assertTrue(plan.needs_confirm)

    def test_two_of_ten_does_not(self):
        self._ten()
        plan = self._plan(self._present(8))
        self.assertEqual(plan.retire_of, (2, 10))
        self.assertFalse(plan.needs_confirm)

    def test_one_already_retired_is_not_retired_again(self):
        self._swc("SWC-GONE", "component:default/gone", name="Gone", status="Retired")
        plan = self._plan(self._linked(self._component("payments-api")))
        self.assertEqual(plan.retires, [])

    def test_a_retired_one_whose_component_is_back_has_its_status_updated(self):
        self._swc("SWC-PAYMENTS-API", "component:default/payments-api", status="Retired")
        plan = self._plan(self._linked(self._component("payments-api", title="Payments API", type="service")))
        self.assertEqual(plan.updates, [pull.Update("software_components", "SWC-PAYMENTS-API", "status",
                                                    "Retired", "Active")])
        self.assertEqual(plan.retires, [])

    # -- the same inputs, the same plan ---------------------------------

    def test_the_same_inputs_give_an_equal_plan(self):
        self._ten()
        group = self._unlinked_group("zebra-crossing-guild")
        entities = self._present(7) + [group, self._component("new-one", owner="zebra-crossing-guild"),
                                       self._component("held-one", system="")]
        first = self._plan(entities)
        self.assertEqual(first, self._plan(entities))
        # Nor does the order a catalog's pages came in move anything.
        self.assertEqual(first, self._plan(list(reversed(entities))))

    # -- review focus ---------------------------------------------------

    def test_two_names_that_make_one_id_add_the_first_and_hold_the_second(self):
        # Catalog order puts the underscore first; the plan goes by entity
        # ref, so which one is held does not turn on the order pages came in.
        plan = self._plan(self._linked(self._component("payments_api"), self._component("payments-api")))
        add = self._only(plan.adds)
        self.assertEqual((add.record_id, add.entity_ref), ("SWC-PAYMENTS-API", "component:default/payments-api"))
        self.assertEqual(add.values["backstage_ref"], "component:default/payments-api")
        held = self._only(plan.held)
        self.assertEqual(held.entity_ref, "component:default/payments_api")
        self.assertIn("SWC-PAYMENTS-API", held.reason)
        self.assertEqual(plan.updates, [])

    def test_a_hand_written_record_at_the_id_is_never_overwritten(self):
        self._swc("SWC-PAYMENTS-API", "", name="Ledger batch scheduler")
        self.model.get("software_components", "SWC-PAYMENTS-API").pop("backstage_ref")
        plan = self._plan(self._linked(self._component("payments-api", title="Payments API")))
        for listed in (plan.adds, plan.links, plan.updates):
            self.assertNotIn("SWC-PAYMENTS-API", [item.record_id for item in listed])
        held = self._only(plan.held)
        self.assertIn("SWC-PAYMENTS-API", held.reason)
        self.assertIn("Ledger batch scheduler", held.reason)

    def test_a_component_moved_to_an_unlinked_system_is_held_not_retired_or_repointed(self):
        self._swc("SWC-PAYMENTS-API", "component:default/payments-api")
        plan = self._plan(self._linked(_entity("System", "zz-unlinked-system"),
                                       self._component("payments-api", title="Payments API", type="service",
                                                       system="zz-unlinked-system")))
        held = self._only(plan.held)
        self.assertEqual(held.entity_ref, "component:default/payments-api")
        self.assertEqual(plan.retires, [])
        self.assertEqual(plan.updates, [])
        self.assertEqual(plan.retire_of, (0, 1))

    # -- one entity, several records; several entities, one record -------

    def test_components_that_all_claim_one_software_component_are_told_only_one_can_be_it(self):
        # Two claims by name alone, of equal strength: neither is taken.
        self._swc("SWC-WEB", "", name="Web")
        self.model.get("software_components", "SWC-WEB").pop("backstage_ref")
        plan = self._plan(self._linked(self._component("web-a", title="Web"), self._component("web-b", title="Web")))
        self.assertEqual(plan.adds, [])
        self.assertEqual([h.entity_ref for h in plan.held], ["component:default/web-a", "component:default/web-b"])
        reason = plan.held[0].reason
        self.assertIn("SWC-WEB", reason)
        self.assertIn("component:default/web-b", reason)
        self.assertIn("only one of them can be it", reason)
        self.assertNotIn("any of", reason)
        # Every route out it names is real: a backstage_ref on the record
        # makes that one's claim explicit, and an explicit claim beats a
        # name; or the others stop matching by title and name.
        self.assertIn("by name", reason)
        self.assertIn("Put backstage_ref: component:default/web-a on SWC-WEB if it is this one", reason)
        self.assertIn("title and a name of their own", reason)

    def test_a_component_two_software_components_name_is_told_to_name_one(self):
        self._swc("SWC-ONE", "component:default/payments-api", name="One")
        self._swc("SWC-TWO", "component:default/payments-api", name="Two")
        held = self._only(self._plan(self._linked(self._component("payments-api"))).held)
        self.assertIn("could be any of the software components SWC-ONE, SWC-TWO", held.reason)
        self.assertIn("backstage_ref: component:default/payments-api on the one it is, and on no other",
                      held.reason)

    def test_groups_that_all_claim_one_org_unit_hold_the_components_they_own(self):
        org = self.unique_orgs[0]
        plan = self._plan([self._system(self.system_id), self._group("team-a", title=org["name"]),
                           self._group("team-b", title=org["name"]), self._component("payments-api", owner="team-a")])
        self.assertEqual(plan.adds, [])
        reason = self._only(plan.held).reason
        self.assertIn(org["org_unit_id"], reason)
        self.assertIn("group:default/team-b", reason)
        self.assertIn("only one of them can be it", reason)
        self.assertNotIn("any of", reason)
        self.assertIn("Put backstage_ref: group:default/team-a on %s if it is this one" % org["org_unit_id"], reason)

    def test_a_group_that_only_shares_a_claimed_org_units_name_is_not_a_second_org_unit(self):
        """One Group claims the org unit by the annotation and keeps it; a
        second of the same title is matched as if its name found nothing,
        and came in beside it as another org unit of that name."""
        org = self.unique_orgs[0]
        plan = self._plan([self._system(self.system_id),
                           self._group("team-a", link=org["org_unit_id"], title=org["name"]),
                           self._group("team-b", title=org["name"]),
                           self._component("payments-api", owner="team-b")])
        self.assertEqual(plan.adds, [])
        held = self._only(plan.held)
        self.assertEqual((held.entity_ref, held.field), ("component:default/payments-api", "owner_org_id"))
        self.assertIn("group:default/team-b", held.reason)
        self.assertIn("has the name of the org unit %s" % org["org_unit_id"], held.reason)
        self.assertIn("a second org unit of that name", held.reason)
        self.assertIn("give the Group a title of its own", held.reason)
        # The one that claims it is the org unit, and its Component comes in under it.
        plan = self._plan([self._system(self.system_id),
                           self._group("team-a", link=org["org_unit_id"], title=org["name"]),
                           self._group("team-b", title=org["name"]),
                           self._component("payments-api", owner="team-a")])
        self.assertEqual(plan.held, [])
        add = self._only(plan.adds)
        self.assertEqual((add.record_type, add.values["owner_org_id"]), ("software_components", org["org_unit_id"]))

    # -- an explicit claim beats a name claim ---------------------------

    def test_a_component_linked_by_ref_keeps_its_record_from_one_that_only_shares_its_title(self):
        self._swc("SWC-WEB", "component:default/web-a", name="Web")
        plan = self._plan(self._linked(self._component("web-a", title="Web", type="website"),
                                       self._component("web-b", title="Web", type="service")))
        self.assertEqual(plan.held, [])
        self.assertEqual(plan.updates, [pull.Update("software_components", "SWC-WEB", "software_type",
                                                    "service", "website")])
        add = self._only([a for a in plan.adds if a.record_type == "software_components"])
        self.assertEqual((add.record_id, add.entity_ref), ("SWC-WEB-B", "component:default/web-b"))

    def test_an_annotation_beats_a_name_as_a_ref_does(self):
        self._swc("SWC-WEB", "", name="Web")
        self.model.get("software_components", "SWC-WEB").pop("backstage_ref")
        plan = self._plan(self._linked(
            self._component("web-a", title="Web", type="service", **{backstage.ID_ANNOTATION: "SWC-WEB"}),
            self._component("web-b", title="Web")))
        self.assertEqual(plan.held, [])
        self.assertIn(pull.Link("software_components", "SWC-WEB", "component:default/web-a", "annotation"), plan.links)
        self.assertEqual([a.record_id for a in plan.adds if a.record_type == "software_components"], ["SWC-WEB-B"])

    def test_two_explicit_claims_on_one_record_are_still_contested(self):
        self._swc("SWC-WEB", "component:default/web-a", name="Web")
        plan = self._plan(self._linked(
            self._component("web-a", title="Web"),
            self._component("web-b", title="Other", **{backstage.ID_ANNOTATION: "SWC-WEB"})))
        self.assertEqual(plan.adds, [])
        self.assertEqual([h.entity_ref for h in plan.held], ["component:default/web-a", "component:default/web-b"])
        reason = plan.held[0].reason
        self.assertIn("only one of them can be it", reason)
        self.assertIn("architecture-as-code/id", reason)
        self.assertIn("backstage_ref", reason)
        self.assertNotIn("by name", reason)

    def test_a_group_two_org_units_name_is_told_to_name_one(self):
        for org_id in (self.org_id, self.other_org_id):
            self.model.get("org_units", org_id)["backstage_ref"] = "group:default/" + OWNER
        plan = self._plan([self._system(self.system_id), self._group(OWNER), self._component("payments-api")])
        reason = self._only(plan.held).reason
        self.assertIn("could be any of the org units", reason)
        self.assertIn(self.org_id, reason)
        self.assertIn(self.other_org_id, reason)

    # -- the drift report says what the plan does ----------------------
    # It promises an add only where the plan adds, and where the plan holds
    # a Component back it says why in the plan's own words.

    ADDS = "In Backstage, absent from the model; a pull adds it."
    HOLDS = "In Backstage, absent from the model; a pull holds it back: "

    def _notes(self, entities):
        catalog = backstage.Catalog(list(entities), 0, "test")
        result = backstage.reconcile(self.model, catalog, self.settings, self.shipped_sot)
        return {r.entity_ref: r.note for r in result.rows
                if r.category == "BACKSTAGE_ONLY" and r.entity_ref.startswith("component:")}

    def test_the_rows_and_the_plan_agree(self):
        entities = self._linked(_entity("System", "zz-unlinked-system"), self._component("payments-api"),
                                self._component("a-library", system=""),
                                self._component("by-a-person", owner="user:jo"),
                                self._component("elsewhere", system="zz-unlinked-system"))
        notes, plan = self._notes(entities), self._plan(entities)
        held = {h.entity_ref: h.reason for h in plan.held}
        added = {a.entity_ref for a in plan.adds if a.record_type == "software_components"}
        self.assertEqual(notes["component:default/payments-api"], self.ADDS)
        self.assertEqual(notes["component:default/a-library"], self.HOLDS + held["component:default/a-library"])
        self.assertIn("spec.system", notes["component:default/a-library"])
        self.assertEqual(set(notes), added | set(held))
        for ref, note in notes.items():
            with self.subTest(ref=ref):
                if ref in added:
                    self.assertEqual(note, self.ADDS)
                else:
                    self.assertEqual(note, self.HOLDS + held[ref])

    def test_an_owner_a_pull_brings_in_is_said_so_on_the_unresolved_row(self):
        # "Link the Group first" was the advice for a Group the next pull
        # brings in itself, because it owns a software component it adds.
        group = self._unlinked_group("zebra-crossing-guild")
        system = self._system(self.system_id)
        system["spec"]["owner"] = "zebra-crossing-guild"
        catalog = backstage.Catalog([system, group, self._component("payments-api", owner="zebra-crossing-guild")],
                                    0, "test")
        result = backstage.reconcile(self.model, catalog, self.settings, self.shipped_sot)
        rows = [r for r in result.rows if r.record_id == self.system_id and r.field == "owner_org_id"]
        self.assertEqual([r.category for r in rows], ["UNRESOLVED_REF"])
        self.assertEqual(rows[0].note, "The Group links to no org unit; a pull brings it in as the org unit "
                                       "ORG-ZEBRA-CROSSING-GUILD, with the software component it owns.")
        # A Group no pull brings in keeps the plain note.
        quiet = self._unlinked_group("quiet-guild")
        system["spec"]["owner"] = "quiet-guild"
        result = backstage.reconcile(self.model, backstage.Catalog([system, quiet], 0, "test"), self.settings,
                                     self.shipped_sot)
        self.assertEqual([r.note for r in result.rows if r.record_id == self.system_id and r.field == "owner_org_id"],
                         ["The Group links to no org unit."])

    def test_a_linked_component_held_back_is_filed_by_why_the_planner_holds_it(self):
        # UNRESOLVED_REF once took every held field, so a Component with no
        # lifecycle read "Link the System, Group or Domain first". The
        # category comes from where the planner makes the reason.
        cases = (
            ({"lifecycle": ""}, "HELD_BACK", "status", "It has no lifecycle"),
            ({"lifecycle": "sunsetting"}, "UNMAPPED_VALUE", "status", '"sunsetting"'),
            ({"owner": "user:jo"}, "HELD_BACK", "owner_org_id", "owned by a User"),
            ({"owner": ""}, "HELD_BACK", "owner_org_id", "names no owner"),
            ({"system": ""}, "HELD_BACK", "system_id", "names no system"),
            ({"system": "api:pay"}, "HELD_BACK", "system_id", "is an API, not a System"),
            ({"system": "zz-nowhere"}, "HELD_BACK", "system_id", "no System in the catalog"),
            ({"system": "zz-unlinked-system"}, "UNRESOLVED_REF", "system_id", "linked to no system in the model"),
        )
        self._swc("SWC-PAYMENTS-API", "component:default/payments-api")
        for spec, category, field, said in cases:
            with self.subTest(spec=spec):
                kwargs = dict(title="Payments API", type="service")
                kwargs.update(spec)
                entities = self._linked(_entity("System", "zz-unlinked-system"), _entity("User", "jo"),
                                        self._component("payments-api", **kwargs))
                result = backstage.reconcile(self.model, backstage.Catalog(entities, 0, "test"), self.settings,
                                             self.shipped_sot)
                rows = [r for r in result.rows if r.record_id == "SWC-PAYMENTS-API"]
                self.assertEqual([(r.category, r.field) for r in rows], [(category, field)])
                self.assertIn(said, rows[0].note)
                self.assertTrue(rows[0].note.startswith("A pull holds it back: "), rows[0].note)
        actions = dict(backstage._ACTIONS)
        self.assertEqual(actions["HELD_BACK"], "Put right what the note names, in Backstage or in the model, "
                                               "then pull again.")

    def test_a_group_a_pull_brings_in_says_so_on_its_own_row(self):
        group = self._unlinked_group("zebra-crossing-guild")
        quiet = self._unlinked_group("quiet-guild")
        catalog = backstage.Catalog([self._system(self.system_id), group, quiet,
                                     self._component("payments-api", owner="zebra-crossing-guild")], 0, "test")
        result = backstage.reconcile(self.model, catalog, self.settings, self.shipped_sot)
        notes = {r.entity_ref: r.note for r in result.rows if r.category == "BACKSTAGE_ONLY"
                 and r.entity_ref.startswith("group:")}
        self.assertEqual(notes, {
            "group:default/zebra-crossing-guild": "In Backstage, absent from the model; a pull brings it in as the "
                                                  "org unit ORG-ZEBRA-CROSSING-GUILD, with the software component "
                                                  "it owns.",
            "group:default/quiet-guild": "In Backstage, absent from the model."})
        self.assertEqual(dict(backstage._ACTIONS)["BACKSTAGE_ONLY"],
                         "Either the model is incomplete, or the entity is not architecture. Never created in the "
                         "model, except a Component, which a pull adds as a software component, and a Group that "
                         "owns one a pull adds or re-owns, which it brings in as an org unit.")

    # -- what a pull does not bring in ----------------------------------

    def test_a_systems_product_given_to_backstage_is_said_to_be_left_alone(self):
        sot = copy.deepcopy(self.shipped_sot)
        sot["systems"]["product"] = "backstage"
        notes = [n for n in self._plan(self._linked(), sot).notes if "product" in n]
        self.assertEqual(notes, ["field_sot.yaml gives a system's product to Backstage, but a pull does not bring it "
                                 "in: a system's product is the product that includes it, set on the product, not a "
                                 "field of the system."])
        self.assertEqual([n for n in self._plan(self._linked()).notes if "product" in n], [])

    def test_a_component_renamed_with_its_title_kept_is_linked_again_by_name(self):
        self._swc("SWC-PAYMENTS-API", "component:default/payments-api", name="Payments API")
        plan = self._plan(self._linked(self._component("payments-svc", title="Payments API", type="service")))
        self.assertEqual([l for l in plan.links if l.record_type == "software_components"],
                         [pull.Link("software_components", "SWC-PAYMENTS-API", "component:default/payments-svc",
                                    "name")])
        self.assertEqual((plan.adds, plan.updates, plan.retires, plan.held), ([], [], [], []))


SECRET = "s3cret-pull-token"


def _component(name, title, system="sys-cardsvc-api", description=None, **annotations):
    """A Component the seed's System and Group resolve: owned by
    org-digital, in production."""
    entity = _entity("Component", name, title=title, annotations=annotations or None, type="service",
                     owner="org-digital", lifecycle="production", system=system)
    if description is not None:
        entity["metadata"]["description"] = description
    return entity


class TestTheCommand(unittest.TestCase):
    """`terrane backstage pull` against a seeded sandbox of its own, with the
    shipped settings and the sample catalog's Systems and Groups, which link
    to the seed by their annotations, plus three Components of its own: the
    seed's seven software components (the sample's, pulled) and these three,
    ten in all, so retiring two is a fifth and not over it, and retiring
    three is over it."""

    def setUp(self):
        self.sandbox = Sandbox(seed=True)
        self.root = self.sandbox.__enter__()
        self.addCleanup(self.sandbox.__exit__, None, None, None)
        shutil.copytree(REPO / "60_SOURCES" / "backstage", self.root / "60_SOURCES" / "backstage")
        # The sandbox's own scratch folder, beside the repository copy.
        self.scratch = self.root.parent
        sample = json.loads((REPO / "60_SOURCES" / "backstage" / "sample_catalog.json").read_text(encoding="utf-8"))
        self.entities = list(sample["items"] if isinstance(sample, dict) else sample) + [
            _component("payments-api", "Payments API", description="Takes card payments."),
            _component("refunds-api", "Refunds API"),
            _component("ledger-feed", "Ledger Feed", system="sys-cardsvc-store"),
        ]
        self.catalog = self._catalog(self.entities)

    # -- helpers --------------------------------------------------------

    def _catalog(self, entities, name="catalog.json"):
        path = self.scratch / name
        path.write_text(json.dumps({"items": entities}), encoding="utf-8")
        return path

    def _without(self, *names):
        return [e for e in self.entities if e["metadata"]["name"] not in names]

    def _main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["--root", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()

    def _pull(self, *more, catalog=None):
        return self._main("backstage", "pull", "--catalog", str(catalog or self.catalog), *more)

    def _tree(self):
        model = self.root / "10_MODEL"
        return {p.relative_to(model).as_posix(): p.read_bytes() for p in sorted(model.rglob("*")) if p.is_file()}

    def _record(self, record_id):
        return load_model(self.root).get("software_components", record_id)

    # -- the brief's three ----------------------------------------------

    def test_a_dry_run_lists_the_change_and_writes_nothing(self):
        before = self._tree()
        code, out, err = self._main("backstage", "pull", "--catalog", str(self.catalog), "--dry-run")
        self.assertEqual(code, 0, err)
        self.assertIn("would add SWC-PAYMENTS-API (Payments API)", out)
        self.assertIn("would add SWC-PAYMENTS-API (Payments API) under SYS-CARDSVC-API", out)
        self.assertRegex(out, r"\d+ file\(s\) would be written")
        self.assertNotIn("Run terrane validate", out)
        self.assertEqual(self._tree(), before)

    def test_a_pull_writes_the_records_and_the_estate_still_validates(self):
        code, out, err = self._main("backstage", "pull", "--catalog", str(self.catalog))
        self.assertEqual(code, 0, err)
        record = load_model(self.root).get("software_components", "SWC-PAYMENTS-API")
        self.assertEqual(record["backstage_ref"], "component:default/payments-api")
        self.assertEqual(self._main("validate")[0], 0)
        self.assertIn("added SWC-PAYMENTS-API (Payments API) under SYS-CARDSVC-API", out)
        self.assertRegex(out, r"\n\d+ file\(s\) written\n")
        self.assertTrue(out.rstrip().endswith("Run terrane validate, then terrane diff to see the change."), out)
        # A file of its own, holding exactly what the plan gave it.
        text = (self.root / "10_MODEL" / "software_components" / "SWC-PAYMENTS-API.yaml").read_text(encoding="utf-8")
        self.assertEqual(text, "\n".join([
            "software_component_id: SWC-PAYMENTS-API", "name: Payments API", "description: Takes card payments.",
            "status: Active", "source: Backstage", "system_id: SYS-CARDSVC-API", "owner_org_id: ORG-DIGITAL",
            "software_type: service", "backstage_ref: component:default/payments-api"]) + "\n")

    def test_the_second_pull_writes_nothing(self):
        self._main("backstage", "pull", "--catalog", str(self.catalog))
        before = self._tree()
        code, out, err = self._main("backstage", "pull", "--catalog", str(self.catalog))
        self.assertIn("0 file(s) written", out)
        self.assertEqual(self._tree(), before)
        self.assertEqual(code, 0, err)
        # At the head of a line: the held-back sentence says "is linked to".
        self.assertNotRegex(out, r"(?m)^(added|linked|updated|retired) ")

    # -- retiring -------------------------------------------------------

    def test_a_retirement_sets_retired_and_leaves_the_file_in_place(self):
        self._pull()
        path = self.root / "10_MODEL" / "software_components" / "SWC-LEDGER-FEED.yaml"
        code, out, err = self._pull(catalog=self._catalog(self._without("ledger-feed"), "less.json"))
        self.assertEqual(code, 0, err)
        self.assertIn("retired SWC-LEDGER-FEED (component:default/ledger-feed is no longer in the catalog)", out)
        self.assertTrue(path.is_file())
        self.assertEqual(self._record("SWC-LEDGER-FEED")["status"], "Retired")
        self.assertEqual(self._record("SWC-LEDGER-FEED")["name"], "Ledger Feed")

    def test_retiring_more_than_a_fifth_needs_confirming(self):
        self._pull()
        before = self._tree()
        self.assertEqual(len(load_model(self.root).all_of("software_components")), 10)
        # Two of ten is a fifth, and a fifth is not more than one.
        code, out, err = self._pull("--dry-run", catalog=self._catalog(self._without("ledger-feed", "refunds-api"),
                                                                       "two.json"))
        self.assertEqual(code, 0, err)
        self.assertNotIn("--confirm-retire", out)
        less = self._catalog(self._without("ledger-feed", "refunds-api", "payments-api")
                             + [_component("new-api", "New API")], "less.json")
        # The dry run shows it all and says what the pull will need.
        code, dry, err = self._pull("--dry-run", catalog=less)
        self.assertEqual(code, 0, err)
        self.assertIn("would retire SWC-LEDGER-FEED", dry)
        self.assertIn("This would retire 3 of 10 software components; the pull will need --confirm-retire.", dry)
        self.assertEqual(self._tree(), before)
        # The real run without it stops and writes nothing, having said the
        # whole plan as the dry run does: what --confirm-retire also lets
        # through (the add) was once left out. The stop is said last.
        code, out, err = self._pull(catalog=less)
        self.assertEqual(code, 2)
        self.assertEqual(out, dry)
        self.assertIn("would add SWC-NEW-API (New API) under SYS-CARDSVC-API", out)
        self.assertIn("would retire SWC-REFUNDS-API (component:default/refunds-api is no longer in the catalog)", out)
        self.assertEqual(err.strip(), "Nothing was written: this would retire 3 of 10 software components. Run again "
                                      "with --confirm-retire if the catalog is whole.")
        self.assertEqual(self._tree(), before)
        # With it, they are retired.
        code, out, err = self._pull("--confirm-retire", catalog=less)
        self.assertEqual(code, 0, err)
        self.assertEqual(self._record("SWC-LEDGER-FEED")["status"], "Retired")
        self.assertEqual(self._record("SWC-REFUNDS-API")["status"], "Retired")

    # -- reading the catalog --------------------------------------------

    def test_a_fetch_that_fails_part_way_writes_nothing_and_shows_no_token(self):
        entities = self.entities

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # the test output stays clean
                pass

            def do_GET(self):  # noqa: N802
                cursor = (parse_qs(urlsplit(self.path).query).get("cursor") or [""])[0]
                if cursor:
                    body, code = b'{"error": "unavailable"}', 503
                else:
                    body, code = json.dumps({"items": entities[:2], "pageInfo": {"nextCursor": "c2"}}).encode(), 200
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        before = self._tree()
        with mock.patch.dict(os.environ, {backstage.TOKEN_ENV: SECRET}):
            code, out, err = self._main("backstage", "pull", "--url", "http://127.0.0.1:%d" % server.server_address[1])
        self.assertEqual(code, 2)
        self.assertIn("503", err)
        self.assertEqual(self._tree(), before)
        self.assertNotIn(SECRET, out)
        self.assertNotIn(SECRET, err)

    def test_an_estate_that_does_not_load_exits_2(self):
        (self.root / "10_MODEL" / "systems" / "SYS-BROKEN.yaml").write_text("system_id: [unclosed\n",
                                                                             encoding="utf-8")
        code, out, err = self._pull("--dry-run")
        self.assertEqual(code, 2)
        self.assertIn("SYS-BROKEN", err)

    # -- where records live ---------------------------------------------

    SHARED = "\n".join([
        "# Two written by hand in one file.",
        "- software_component_id: SWC-HAND-A",
        "  name: Old title",
        "  status: Active",
        "  system_id: SYS-CARDSVC-API",
        "  owner_org_id: ORG-DIGITAL",
        "  software_type: service",
        "  backstage_ref: component:default/hand-a",
        "",
        "# The second, which nothing in the catalog names.",
        "- software_component_id: SWC-HAND-B",
        "  name: Hand B",
        "  status: Active",
        "  system_id: SYS-CARDSVC-API",
        "  owner_org_id: ORG-DIGITAL",
        "  software_type: library",
    ]) + "\n"

    def test_an_update_to_a_record_in_a_shared_file_changes_only_its_lines(self):
        folder = self.root / "10_MODEL" / "software_components"
        folder.mkdir(exist_ok=True)
        (folder / "by-hand.yaml").write_text(self.SHARED, encoding="utf-8")
        catalog = self._catalog(self.entities + [_component("hand-a", "New title")], "hand.json")
        code, out, err = self._pull(catalog=catalog)
        self.assertEqual(code, 0, err)
        self.assertIn("updated SWC-HAND-A name from Old title to New title", out)
        self.assertEqual((folder / "by-hand.yaml").read_text(encoding="utf-8"),
                         self.SHARED.replace("  name: Old title", "  name: New title"))

    def test_a_field_backstage_dropped_is_taken_off_the_record(self):
        self._pull()
        entities = copy.deepcopy(self.entities)
        payments = next(e for e in entities if e["metadata"]["name"] == "payments-api")
        del payments["metadata"]["description"]
        code, out, err = self._pull(catalog=self._catalog(entities, "dropped.json"))
        self.assertEqual(code, 0, err)
        text = (self.root / "10_MODEL" / "software_components" / "SWC-PAYMENTS-API.yaml").read_text(encoding="utf-8")
        self.assertNotIn("description", text)
        self.assertNotIn('""', text)
        self.assertNotIn("description", self._record("SWC-PAYMENTS-API"))
        # And the next pull of that catalog has nothing left to do.
        before = self._tree()
        self.assertIn("0 file(s) written", self._pull(catalog=self._catalog(entities, "dropped.json"))[1])
        self.assertEqual(self._tree(), before)

    def test_a_name_with_a_colon_a_quote_and_an_accent_reads_back_equal(self):
        title, description = 'Café: "Pagos" API', 'Señal: "rápida", sin pérdida'
        catalog = self._catalog(self.entities + [_component("cafe-api", title, description=description)], "cafe.json")
        code, out, err = self._pull(catalog=catalog)
        self.assertEqual(code, 0, err)
        record = self._record("SWC-CAFE-API")
        self.assertEqual((record["name"], record["description"]), (title, description))
        before = self._tree()
        self.assertIn("0 file(s) written", self._pull(catalog=catalog)[1])
        self.assertEqual(self._tree(), before)

    def test_a_hash_and_a_trailing_colon_are_written_and_read_back_equal(self):
        # Until the writer quoted them, ` #` started a comment and the title
        # read back as "Ledger", and "API:" made the file unreadable; the
        # pull refused both rather than write them wrong.
        catalog = self._catalog(self.entities + [
            _component("ledger-two", "Ledger #2", description="Fast #1 path"),
            _component("gateway-api", "API:", description="Ends in a colon:"),
        ], "hash.json")
        code, out, err = self._pull(catalog=catalog)
        self.assertEqual(code, 0, err)
        self.assertNotIn("cannot", out)
        ledger, gateway = self._record("SWC-LEDGER-TWO"), self._record("SWC-GATEWAY-API")
        self.assertEqual((ledger["name"], ledger["description"]), ("Ledger #2", "Fast #1 path"))
        self.assertEqual((gateway["name"], gateway["description"]), ("API:", "Ends in a colon:"))
        before = self._tree()
        self.assertIn("0 file(s) written", self._pull(catalog=catalog)[1])
        self.assertEqual(self._tree(), before)

    def test_a_value_that_would_not_read_back_is_not_written(self):
        # The read-back stays as the second check. The writer and the reader
        # now agree on every string the round-trip test holds, so the
        # disagreement is made here: the writer as it was before it quoted
        # ` #`. The record is left out and said, not written wrong.
        from terrane import importer

        catalog = self._catalog(self.entities + [_component("ledger-two", "Ledger #2")], "hash.json")
        with mock.patch.object(importer, "_yaml_scalar", lambda value, flow=False: str(value)):
            code, out, err = self._pull(catalog=catalog)
        self.assertEqual(code, 0, err)
        self.assertIsNone(self._record("SWC-LEDGER-TWO"))
        self.assertIn('cannot add SWC-LEDGER-TWO: its name, "Ledger #2", would read back as "Ledger"', out)
        self.assertIsNotNone(self._record("SWC-PAYMENTS-API"))

    # -- the picture ----------------------------------------------------

    def test_a_picture_that_cannot_be_saved_is_said_in_a_line(self):
        # Under a path that is a file: an OSError, which was a traceback.
        blocker = self.scratch / "not-a-folder"
        blocker.write_text("in the way", encoding="utf-8")
        before = self._tree()
        code, out, err = self._pull("--dry-run", "--picture", str(blocker / "pull.svg"))
        self.assertEqual(code, 2)
        self.assertIn("The picture could not be saved at", err)
        self.assertIn("nothing was written", err)
        self.assertNotIn("Traceback", err)
        self.assertEqual(self._tree(), before)

    def test_the_picture_of_a_dry_run_is_drawn_and_nothing_is_written(self):
        before = self._tree()
        target = self.scratch / "pull.svg"
        code, out, err = self._pull("--dry-run", "--picture", str(target))
        self.assertEqual(code, 0, err)
        svg = target.read_text(encoding="utf-8")
        self.assertTrue(svg.lstrip().startswith("<svg") or svg.lstrip().startswith("<?xml"), svg[:80])
        self.assertIn("Payments API", svg)
        self.assertIn(str(target), out)
        self.assertEqual(self._tree(), before)

    # -- review focus 5 -------------------------------------------------

    def test_a_linked_record_that_cannot_be_changed_here_is_listed_and_the_rest_written(self):
        # The seed's org units live in a file the business-layer import
        # rewrites, so a link a Group asks for is refused there. (The
        # sample's own three Groups find theirs already on the org units.)
        group = _entity("Group", "payments-ops", annotations={backstage.ID_ANNOTATION: "ORG-PAYMENTS"}, type="team")
        code, out, err = self._pull(catalog=self._catalog(self.entities + [group], "group.json"))
        self.assertEqual(code, 0, err)
        # One line: the link is not written to the file and why, where the
        # line goes (the reason names it), and that the record is matched for
        # this pull all the same; read above "would add ... under", the bare
        # refusal read as the link failing outright.
        lines = [line for line in out.splitlines() if "ORG-PAYMENTS" in line]
        self.assertEqual(len(lines), 1, out)
        self.assertRegex(lines[0], r"^cannot link ORG-PAYMENTS to group:default/payments-ops in its file: Imported "
                                   r"from .*org_units\.yaml.*\. For this pull it is matched all the same, by the "
                                   r"architecture-as-code/id annotation\.$")
        self.assertNotIn("linked ORG-PAYMENTS", out)
        self.assertNotIn(b"group:default/payments-ops", (self.root / "10_MODEL" / "org_units" / "org_units.yaml").read_bytes())
        self.assertIsNotNone(self._record("SWC-PAYMENTS-API"))
        self.assertEqual(load_model(self.root).get("systems", "SYS-CARDSVC-API")["backstage_ref"],
                         "system:default/sys-cardsvc-api")

    # -- writing fails part way -----------------------------------------

    def test_a_write_that_fails_part_way_says_which_files_were_written(self):
        # A system the catalog links that carries no backstage_ref yet, so
        # the pull changes its file.
        locked = self.root / "10_MODEL" / "systems" / "SYS-CRM.yaml"
        os.chmod(locked, stat.S_IREAD)
        self.addCleanup(os.chmod, locked, stat.S_IREAD | stat.S_IWRITE)
        crm = _entity("System", "crm", annotations={backstage.ID_ANNOTATION: "SYS-CRM"})
        code, out, err = self._pull(catalog=self._catalog(self.entities + [crm], "crm.json"))
        self.assertEqual(code, 2)
        self.assertIn("SYS-CRM.yaml was not written", err)
        self.assertIn("SWC-PAYMENTS-API.yaml was written", err)
        # New files go first, so what was written is whole records.
        self.assertIsNotNone(self._record("SWC-PAYMENTS-API"))

    # -- the drift report and the pull say the same ---------------------

    def _inputs(self, catalog):
        folder = self.root / "60_SOURCES" / "backstage"
        return (load_model(self.root), backstage.read_catalog_file(catalog), backstage.load_settings(folder),
                backstage.load_field_sot(folder / "field_sot.yaml"))

    def _drift(self, catalog):
        return backstage.reconcile(*self._inputs(catalog)).rows

    def _next(self, catalog):
        """The next pull's plan, and the records it would change that it
        can change: a link the estate refuses is planned on every run."""
        model, read, settings, sot = self._inputs(catalog)
        plan = backstage.plan_pull(model, read, settings, sot)
        refused = {i for i, _why in backstage.apply_plan(model, self.root, plan).refused}
        acted = {item.record_id for items in (plan.adds, plan.links, plan.updates, plan.retires) for item in items}
        return plan, acted - refused

    def test_a_wrapped_description_pulled_is_no_mismatch_in_the_report(self):
        # The pull writes it on one line and compares it so; the report
        # compared it raw and listed it as a mismatch after every pull.
        entities = copy.deepcopy(self.entities)
        payments = next(e for e in entities if e["metadata"]["name"] == "payments-api")
        payments["metadata"]["description"] = "Takes card payments,\n  wrapped over two lines.\n"
        catalog = self._catalog(entities, "wrapped.json")
        self.assertEqual(self._pull(catalog=catalog)[0], 0)
        self.assertEqual(self._record("SWC-PAYMENTS-API")["description"], "Takes card payments, wrapped over two lines.")
        rows = [r for r in self._drift(catalog) if r.record_id == "SWC-PAYMENTS-API"]
        self.assertEqual([r.category for r in rows], ["LINKED_OK"])
        # A real difference in the words still shows.
        payments["metadata"]["description"] = "Takes refunds,\n  wrapped too."
        rows = [r for r in self._drift(self._catalog(entities, "differs.json")) if r.record_id == "SWC-PAYMENTS-API"]
        self.assertEqual([(r.category, r.field, r.model_value, r.backstage_value, r.note) for r in rows],
                         [("ATTR_MISMATCH", "description", "Takes card payments, wrapped over two lines.",
                           "Takes refunds, wrapped too.", "source of truth: backstage")])

    def test_after_a_pull_the_report_lists_nothing_the_next_pull_would_do(self):
        self._pull()
        entities = copy.deepcopy(self.entities)
        by_name = {e["metadata"]["name"]: e for e in entities}
        by_name["payments-api"]["spec"]["system"] = "sys-cardsvc-store"     # moved, to a linked system
        by_name["refunds-api"]["spec"]["system"] = "zz-unlinked-system"     # moved, to one the model lacks
        entities.append(_entity("System", "zz-unlinked-system"))             # ledger-feed: unchanged
        catalog = self._catalog(entities, "moved.json")
        # Before the pull the move is a mismatch Backstage wins; it read
        # LINKED_OK, system_id never compared.
        rows = [r for r in self._drift(catalog) if r.record_id == "SWC-PAYMENTS-API"]
        self.assertEqual([(r.category, r.field, r.model_value, r.backstage_value, r.note) for r in rows],
                         [("ATTR_MISMATCH", "system_id", "SYS-CARDSVC-API", "SYS-CARDSVC-STORE",
                           "source of truth: backstage")])
        self.assertEqual(self._pull(catalog=catalog)[0], 0)
        plan, acted = self._next(catalog)
        self.assertEqual(acted, set(), plan)
        rows = [r for r in self._drift(catalog) if r.record_type == "software_components"]
        # No row for a software component the next pull would act on, and
        # each row there is one it will not settle by itself: here, the
        # one it holds back, said in the pull's own words.
        held = {h.entity_ref: h.reason for h in plan.held}
        for row in rows:
            with self.subTest(row=row):
                self.assertNotIn(row.record_id, acted)
                if row.category != "LINKED_OK":
                    self.assertIn(row.entity_ref, held)
                    self.assertIn(held[row.entity_ref], row.note)
        by_id = {}
        for row in rows:
            by_id.setdefault(row.record_id, []).append((row.category, row.field))
        self.assertEqual(by_id["SWC-PAYMENTS-API"], [("LINKED_OK", "")])
        self.assertEqual(by_id["SWC-LEDGER-FEED"], [("LINKED_OK", "")])
        self.assertEqual(by_id["SWC-REFUNDS-API"], [("UNRESOLVED_REF", "system_id")])

    # -- a Component renamed, or moved ----------------------------------

    def test_a_component_renamed_with_its_title_kept_keeps_its_record(self):
        self._pull()
        entities = copy.deepcopy(self.entities)
        next(e for e in entities if e["metadata"]["name"] == "payments-api")["metadata"]["name"] = "payments-svc"
        code, out, err = self._pull(catalog=self._catalog(entities, "renamed.json"))
        self.assertEqual(code, 0, err)
        self.assertIn("linked SWC-PAYMENTS-API to component:default/payments-svc", out)
        self.assertNotRegex(out, r"(?m)^(added|retired) ")
        record = self._record("SWC-PAYMENTS-API")
        self.assertEqual((record["backstage_ref"], record["status"]), ("component:default/payments-svc", "Active"))
        self.assertIsNone(self._record("SWC-PAYMENTS-SVC"))

    def test_a_component_moved_between_linked_systems_is_repointed_on_one_line(self):
        self._pull()
        path = self.root / "10_MODEL" / "software_components" / "SWC-PAYMENTS-API.yaml"
        before = path.read_text(encoding="utf-8")
        entities = copy.deepcopy(self.entities)
        next(e for e in entities if e["metadata"]["name"] == "payments-api")["spec"]["system"] = "sys-cardsvc-store"
        catalog = self._catalog(entities, "moved.json")
        code, out, err = self._pull(catalog=catalog)
        self.assertEqual(code, 0, err)
        self.assertIn("updated SWC-PAYMENTS-API system_id from SYS-CARDSVC-API to SYS-CARDSVC-STORE", out)
        self.assertEqual(path.read_text(encoding="utf-8"),
                         before.replace("system_id: SYS-CARDSVC-API\n", "system_id: SYS-CARDSVC-STORE\n"))
        tree = self._tree()
        self.assertIn("0 file(s) written", self._pull(catalog=catalog)[1])
        self.assertEqual(self._tree(), tree)

    # -- an entity listed twice -----------------------------------------

    def test_an_entity_listed_twice_is_read_once_and_both_commands_say_so(self):
        payments = next(e for e in self.entities if e["metadata"]["name"] == "payments-api")
        group = next(e for e in self.entities if e["kind"] == "Group")
        catalog = self._catalog(self.entities + [copy.deepcopy(payments), copy.deepcopy(group)], "twice.json")
        code, out, err = self._pull("--dry-run", catalog=catalog)
        self.assertEqual(code, 0, err)
        said = "2 repeats left out: an entity listed more than once is read once, as first listed"
        self.assertIn(said, out)
        self.assertNotIn("payments-api: It", out)
        self.assertNotIn("held back component:default/payments-api", out)
        self.assertIn("would add SWC-PAYMENTS-API (Payments API) under SYS-CARDSVC-API", out)
        code, out, err = self._main("backstage", "drift", "--catalog", str(catalog), "--out", str(self.scratch / "d"))
        self.assertEqual(code, 0, err)
        self.assertIn(said, out)

    # -- a record whose file does not say it ----------------------------

    def test_a_record_whose_file_no_longer_reads_is_refused_not_written_from_memory(self):
        # Built from the loaded record instead, a shape's fields were once
        # written into its product's file. Refused, with the reason.
        self._pull()
        entities = copy.deepcopy(self.entities)
        next(e for e in entities if e["metadata"]["name"] == "payments-api")["metadata"]["description"] = "New words."
        model, read, settings, sot = self._inputs(self._catalog(entities, "changed.json"))
        plan = backstage.plan_pull(model, read, settings, sot)
        self.assertIn("SWC-PAYMENTS-API", [u.record_id for u in plan.updates])
        path = self.root / "10_MODEL" / "software_components" / "SWC-PAYMENTS-API.yaml"
        for text, why in (("software_component_id: [unclosed\n", "SWC-PAYMENTS-API.yaml could not be read"),
                          ("software_component_id: SWC-SOMETHING-ELSE\nname: Else\n",
                           "SWC-PAYMENTS-API.yaml no longer holds it")):
            with self.subTest(why=why):
                path.write_text(text, encoding="utf-8")
                written = backstage.apply_plan(model, self.root, plan)
                self.assertNotIn(path.resolve(), {p.resolve() for p in written.files})
                reason = dict(written.refused)["SWC-PAYMENTS-API"]
                self.assertIn(why, reason)
                self.assertNotIn("\n", reason)

    def test_a_record_that_would_not_parse_is_refused_in_one_line_naming_the_field(self):
        # The reason once carried the parser's own message, several lines of
        # it, and named no field.
        from terrane import importer

        # An open quote, which neither reader takes: `API:` unquoted stops
        # PyYAML alone, and the reader the package carries, the only one the
        # public check has, read it back as itself and the record was written.
        catalog = self._catalog(self.entities + [_component("gateway-api", '"API')], "quote.json")
        with mock.patch.object(importer, "_yaml_scalar", lambda value, flow=False: str(value)):
            code, out, err = self._pull(catalog=catalog)
        self.assertEqual(code, 0, err)
        self.assertIsNone(self._record("SWC-GATEWAY-API"))
        lines = [line for line in out.splitlines() if "SWC-GATEWAY-API" in line]
        self.assertEqual(lines, ["cannot add SWC-GATEWAY-API: its name would not read back from its file, which would "
                                 "not parse, so it is not written."])


class TestTheSampleEstate(unittest.TestCase):
    """The sample estate's software components came from a real pull of its
    sample catalog, not from a hand that wrote them. The estate is the test
    seed `terrane refresh` writes from `10_MODEL/`; the catalog and its
    settings are read from the repository and nothing is written there."""

    @classmethod
    def setUpClass(cls):
        folder = REPO / "60_SOURCES" / "backstage"
        cls.model = seeded_model()
        cls.plan = backstage.plan_pull(cls.model, backstage.read_catalog_file(folder / "sample_catalog.json"),
                                       backstage.load_settings(folder),
                                       backstage.load_field_sot(folder / "field_sot.yaml"))

    def test_the_sample_estate_is_what_a_pull_of_its_sample_catalog_leaves(self):
        # The committed records are a pull's, so a second pull of the same
        # catalog plans nothing: not even a link it could not write, since
        # the records a shape makes or an import rewrites carry theirs.
        plan = self.plan
        self.assertEqual((plan.adds, plan.links, plan.updates, plan.retires), ([], [], [], []))

    def test_the_sample_holds_one_component_back_and_says_why(self):
        self.assertEqual(len(self.plan.held), 1, self.plan.held)
        self.assertTrue(self.plan.held[0].reason.endswith("."), self.plan.held[0])

    def test_the_sample_estate_has_software_components_under_several_systems(self):
        components = self.model.all_of("software_components")
        self.assertGreaterEqual(len(components), 4)
        self.assertGreaterEqual(len({c["system_id"] for c in components}), 2)
        for c in components:
            self.assertEqual(c.get("source"), "Backstage", c)
            self.assertTrue(str(c.get("backstage_ref") or "").startswith("component:default/"), c)

    def test_a_link_on_a_product_on_a_shape_writes_its_one_line(self):
        # The loaded product holds what its shape folds in (its patterns,
        # its layer fields); the link was once written from that, and the
        # sample's Card Servicing gained a pattern and three fields with
        # its backstage_ref. A copy of the repository's estate, the
        # product's link taken off, is linked again; nothing else moves.
        from terrane.join import estate_copy

        tmp = Path(tempfile.mkdtemp(prefix="aac-link-"))
        self.addCleanup(remove_scratch, tmp, "aac-link-")
        root = estate_copy(REPO, tmp)
        product = root / "10_MODEL" / "products" / "PRD-CARD-SERVICING.yaml"
        line = "backstage_ref: domain:default/prd-card-servicing\n"
        linked = product.read_text(encoding="utf-8")
        self.assertEqual(linked.count(line), 1)
        unlinked = linked.replace(line, "")
        product.write_text(unlinked, encoding="utf-8", newline="\n")
        folder = REPO / "60_SOURCES" / "backstage"
        model = load_model(root)
        plan = backstage.plan_pull(model, backstage.read_catalog_file(folder / "sample_catalog.json"),
                                   backstage.load_settings(folder), backstage.load_field_sot(folder / "field_sot.yaml"))
        self.assertEqual(plan.links, [backstage.Link("products", "PRD-CARD-SERVICING",
                                                     "domain:default/prd-card-servicing", "annotation")])
        written = backstage.apply_plan(model, root, plan)
        self.assertEqual(written.refused, [])
        self.assertEqual({p.resolve(): t for p, t in written.files.items()},
                         {product.resolve(): (unlinked, unlinked + line)})

    def test_the_second_estate_has_none(self):
        # Read where it lies, as test_second_estate.py reads it; nothing is written.
        model = load_model(REPO / "90_EXAMPLE" / "thurman-health")
        self.assertEqual(model.all_of("software_components"), [])


if __name__ == "__main__":
    unittest.main()
