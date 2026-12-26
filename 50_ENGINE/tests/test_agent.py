"""The tools an agent is given over a catalog: what it may read, what it
may propose, and that it writes nothing."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from _fixture import Sandbox, remove_scratch, seeded_root

from terrane import agent


class TestDescribeAndSearch(unittest.TestCase):
    def test_the_catalog_says_its_types_fields_and_views(self) -> None:
        said = agent.describe_catalog(seeded_root())
        types = {t["type"]: t for t in said["types"]}
        self.assertEqual(types["systems"]["id_field"], "system_id")
        self.assertGreater(types["systems"]["count"], 0)
        # A field every type has is said once, and a type says only its own:
        # said under each type, the fields were two thirds of the reply.
        self.assertIn("name", said["every_type"]["required"])
        self.assertEqual(said["every_type"]["values"]["status"][0], "Proposed")
        self.assertNotIn("name", types["systems"]["required"] + types["systems"]["optional"])
        self.assertIn("owner_org_id", types["systems"]["required"])
        self.assertIn("hosting", types["systems"]["optional"])
        self.assertIn("AWS", types["systems"]["values"]["hosting"])
        from terrane.schema import ENTITY_TYPES
        for name, entity_type in ENTITY_TYPES.items():
            told = set(said["every_type"]["required"] + said["every_type"]["optional"]
                       + types[name]["required"] + types[name]["optional"])
            self.assertEqual(told, {f.name for f in entity_type.fields}, name)
        import json
        self.assertLess(len(json.dumps(said, separators=(",", ":"))), 30000)
        views = {v["view"]: v for v in said["views"]}
        self.assertEqual(views["product-architecture"]["subject"], "products")
        self.assertEqual(views["application-landscape"]["subject"], "")

    def test_a_search_returns_ids_a_later_call_can_use(self) -> None:
        found = agent.search_catalog(seeded_root(), "card servicing")
        self.assertEqual(found["hits"][0]["id"], "PRD-CARD-SERVICING")
        self.assertEqual(found["hits"][0]["type"], "products")
        self.assertTrue(found["hits"][0]["all_words"])
        self.assertEqual(found["said"], "")

    def test_a_search_can_be_kept_to_one_type(self) -> None:
        found = agent.search_catalog(seeded_root(), "ledger", type="systems")
        self.assertTrue(found["hits"])
        self.assertEqual({h["type"] for h in found["hits"]}, {"systems"})

    def test_a_loose_match_is_said_to_be_loose(self) -> None:
        # The search finds Quality Engineering for this, on one word of three.
        found = agent.search_catalog(seeded_root(), "quantum settlement engine")
        self.assertFalse(any(h["all_words"] for h in found["hits"]), found)
        self.assertTrue(found["said"].startswith("nothing recorded matches"), found["said"])
        self.assertIn("quantum settlement engine", found["said"])

    def test_a_type_the_catalog_does_not_have_is_refused(self) -> None:
        with self.assertRaises(agent.AgentError) as caught:
            agent.search_catalog(seeded_root(), "ledger", type="microservices")
        self.assertIn("systems", str(caught.exception))

    def test_a_limit_is_capped_and_said(self) -> None:
        found = agent.search_catalog(seeded_root(), "card", limit=5000)
        self.assertLessEqual(len(found["hits"]), agent.LIMIT_MAX)
        self.assertTrue(found["capped"])


class TestDrawAndImpact(unittest.TestCase):
    def setUp(self) -> None:
        self.out = Path(tempfile.mkdtemp(prefix="aac-agent-"))
        self.addCleanup(remove_scratch, self.out, "aac-agent-")

    def test_a_view_of_one_record_is_drawn_to_a_file(self) -> None:
        drawn = agent.draw_view(seeded_root(), self.out, "product-architecture", "PRD-CARD-SERVICING")
        self.assertEqual(drawn["state"], "drawn")
        path = Path(drawn["file"])
        self.assertEqual(path.parent, self.out)
        self.assertTrue(path.read_text(encoding="utf-8").lstrip().startswith("<svg"))
        self.assertIn("Card Servicing", drawn["title"])

    def test_a_view_of_the_whole_estate_takes_no_subject(self) -> None:
        drawn = agent.draw_view(seeded_root(), self.out, "application-landscape")
        self.assertEqual(drawn["state"], "drawn")
        # The engine draws every flow beside what was asked for; one file is saved.
        self.assertEqual([p.name for p in self.out.iterdir()], [Path(drawn["file"]).name])

    def test_an_unknown_view_is_refused_with_the_views_there_are(self) -> None:
        with self.assertRaises(agent.AgentError) as caught:
            agent.draw_view(seeded_root(), self.out, "quantum-topology")
        self.assertIn("application-landscape", str(caught.exception))

    def test_a_record_that_is_not_there_is_refused(self) -> None:
        with self.assertRaises(agent.AgentError) as caught:
            agent.draw_view(seeded_root(), self.out, "product-architecture", "PRD-QUANTUM")
        self.assertIn("search_catalog", str(caught.exception))

    def test_a_subject_of_the_wrong_type_is_refused_by_type(self) -> None:
        with self.assertRaises(agent.AgentError) as caught:
            agent.draw_view(seeded_root(), self.out, "product-architecture", "SYS-CORE-LEDGER")
        self.assertIn("products", str(caught.exception))

    def test_a_subject_view_without_its_subject_is_refused(self) -> None:
        with self.assertRaises(agent.AgentError) as caught:
            agent.draw_view(seeded_root(), self.out, "product-architecture")
        self.assertIn("products", str(caught.exception))

    def test_a_subject_given_to_a_view_of_the_whole_estate_is_refused(self) -> None:
        # Drawn anyway, the picture would look like an answer about the record.
        with self.assertRaises(agent.AgentError) as caught:
            agent.draw_view(seeded_root(), self.out, "application-landscape", "PRD-CARD-SERVICING")
        self.assertIn("whole estate", str(caught.exception))

    def test_path_characters_write_nothing_outside_the_folder(self) -> None:
        for view, subject in (("../escape", ""), ("product-architecture", "../../PRD-X"), ("a/b", "")):
            with self.assertRaises(agent.AgentError):
                agent.draw_view(seeded_root(), self.out, view, subject)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_what_depends_on_a_record(self) -> None:
        found = agent.impact_of(seeded_root(), "SYS-GL")
        self.assertFalse(found["capped"])
        self.assertEqual(found["root"], "SYS-GL")
        self.assertIn("downstream", found)
        self.assertIn("upstream", found)

    def test_impact_of_nothing_recorded_is_refused_and_depth_is_capped(self) -> None:
        with self.assertRaises(agent.AgentError):
            agent.impact_of(seeded_root(), "SYS-QUANTUM")
        self.assertTrue(agent.impact_of(seeded_root(), "SYS-GL", depth=99)["capped"])


NEW_SERVICE = {
    "systems": [{"system_id": "SYS-CHARGEBACK-ANALYTICS", "name": "Chargeback Analytics",
                 "company_domain": "Payments", "hosting": "Azure", "criticality": "Medium"}],
    "interfaces": [{"interface_id": "INT-CHARGEBACK-LEDGER", "source_system_id": "SYS-CHARGEBACK-ANALYTICS",
                    "target_system_id": "SYS-CORE-LEDGER", "protocol": "HTTPS",
                    "integration_style": "Request-response"}],
}


def _files(root: Path) -> dict:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted((root / "10_MODEL").rglob("*")) if p.is_file()}


class TestProposeChange(unittest.TestCase):
    def setUp(self) -> None:
        self.out = Path(tempfile.mkdtemp(prefix="aac-agent-"))
        self.addCleanup(remove_scratch, self.out, "aac-agent-")

    def test_a_new_service_is_ready_pictured_and_the_catalog_untouched(self) -> None:
        root = seeded_root()
        before = _files(root)
        said = agent.propose_change(root, self.out, NEW_SERVICE, owner="ORG-FRAUD", requester="a.person")
        self.assertEqual(said["state"], "ready", said)
        self.assertEqual(said["adds"]["systems"], ["SYS-CHARGEBACK-ANALYTICS"])
        self.assertEqual(said["connections"], 1)
        self.assertTrue(Path(said["picture"]).read_text(encoding="utf-8").lstrip().startswith("<svg"))
        saved = json.loads(Path(said["file"]).read_text(encoding="utf-8"))
        self.assertEqual(saved["requester"], "a.person")
        self.assertEqual(saved["owner"], "ORG-FRAUD")
        self.assertEqual(_files(root), before)

    def test_the_same_proposal_has_the_same_id(self) -> None:
        root = seeded_root()
        one = agent.propose_change(root, self.out, NEW_SERVICE, owner="ORG-FRAUD")
        two = agent.propose_change(root, self.out, NEW_SERVICE, owner="ORG-FRAUD")
        self.assertEqual(one["proposal"], two["proposal"])
        self.assertRegex(one["proposal"], r"^P-[0-9a-f]{10}$")

    def test_a_near_match_stops_until_it_is_named_same_or_new(self) -> None:
        near = {"systems": [{"system_id": "SYS-CORE-CARD-LEDGER-PLATFORM", "name": "Core Card Ledger Platform",
                             "company_domain": "Payments"}]}
        root = seeded_root()
        said = agent.propose_change(root, self.out, near, owner="ORG-FRAUD")
        self.assertEqual(said["state"], "needs_decision", said)
        asked = said["decide"][0]
        self.assertEqual(asked["id"], "SYS-CORE-CARD-LEDGER-PLATFORM")
        self.assertIn("SYS-CORE-LEDGER", [c["id"] for c in asked["candidates"]])
        same = agent.propose_change(root, self.out, near, owner="ORG-FRAUD",
                                    same={"SYS-CORE-CARD-LEDGER-PLATFORM": "SYS-CORE-LEDGER"})
        self.assertEqual(same["state"], "nothing_new", same)
        new = agent.propose_change(root, self.out, near, owner="ORG-FRAUD",
                                   new=["SYS-CORE-CARD-LEDGER-PLATFORM"])
        self.assertEqual(new["state"], "ready", new)

    def test_no_owner_stops_it_and_no_placeholder_is_proposed(self) -> None:
        root = seeded_root()
        said = agent.propose_change(root, self.out, NEW_SERVICE)
        self.assertEqual(said["state"], "needs_decision", said)
        self.assertEqual(said["owner_needed"], ["SYS-CHARGEBACK-ANALYTICS"])
        self.assertFalse((self.out / "proposals").exists())

    def test_an_owner_that_is_not_an_org_unit_here_is_refused(self) -> None:
        root = seeded_root()
        said = agent.propose_change(root, self.out, NEW_SERVICE, owner="ORG-QUANTUM")
        self.assertEqual(said["state"], "refused")
        self.assertIn("ORG-QUANTUM", said["problems"][0])

    def test_the_metamodel_is_out_of_reach(self) -> None:
        root = seeded_root()
        typed = agent.propose_change(root, self.out, {"microservices": [{"name": "Ledger Sync"}]})
        self.assertEqual(typed["state"], "refused")
        self.assertIn("microservices", typed["problems"][0])
        fielded = dict(NEW_SERVICE, systems=[dict(NEW_SERVICE["systems"][0], blast_radius="large")])
        said = agent.propose_change(root, self.out, fielded, owner="ORG-FRAUD")
        self.assertEqual(said["state"], "refused")
        self.assertIn("blast_radius", said["problems"][0])
        for key in ("views", "model", "landing_zone"):
            other = agent.propose_change(root, self.out, dict(NEW_SERVICE, **{key: ["system-context"]}))
            self.assertEqual(other["state"], "refused", key)

    def test_a_connection_to_nothing_recorded_is_refused(self) -> None:
        dangling = dict(NEW_SERVICE, interfaces=[dict(NEW_SERVICE["interfaces"][0],
                                                      target_system_id="SYS-QUANTUM")])
        root = seeded_root()
        said = agent.propose_change(root, self.out, dangling, owner="ORG-FRAUD")
        self.assertEqual(said["state"], "refused")
        self.assertTrue(any("SYS-QUANTUM" in p for p in said["problems"]), said)

    def test_a_value_outside_a_fields_closed_list_is_refused(self) -> None:
        odd = dict(NEW_SERVICE, systems=[dict(NEW_SERVICE["systems"][0], criticality="Galactic")])
        root = seeded_root()
        said = agent.propose_change(root, self.out, odd, owner="ORG-FRAUD")
        self.assertEqual(said["state"], "refused", said)
        self.assertTrue(any("Galactic" in p for p in said["problems"]), said)

    def test_records_that_are_not_records_are_refused_not_raised(self) -> None:
        root = seeded_root()
        for records in ("a ledger", {"systems": "SYS-X"}, {"systems": [7]}, {"systems": [{"name": "No id"}]}, {}):
            said = agent.propose_change(root, self.out, records, owner="ORG-FRAUD")
            self.assertEqual(said["state"], "refused", records)
            self.assertTrue(said["problems"], records)

    def test_an_estate_already_failing_is_judged_on_what_the_proposal_adds(self) -> None:
        with Sandbox(seed=True) as root:
            # A fault that was there before: an interface to a system that is not.
            broken = root / "10_MODEL" / "interfaces" / "INT-BROKEN-BEFORE.yaml"
            broken.write_text("interface_id: INT-BROKEN-BEFORE\nname: Broken before\nsource_system_id: SYS-GL\n"
                              "target_system_id: SYS-NOT-HERE\nprotocol: HTTPS\n", encoding="utf-8")
            said = agent.propose_change(root, self.out, NEW_SERVICE, owner="ORG-FRAUD")
            self.assertEqual(said["state"], "ready", said)


class TestWhatTheReviewFound(unittest.TestCase):
    """Each of these came back `ready`, or raised, before a fresh reader
    tried them on the first build."""

    def setUp(self) -> None:
        self.out = Path(tempfile.mkdtemp(prefix="aac-agent-"))
        self.addCleanup(remove_scratch, self.out, "aac-agent-")
        self.root = seeded_root()

    def _propose(self, records, **more) -> dict:
        return agent.propose_change(self.root, self.out, records, **more)

    def test_the_placeholder_owner_is_never_proposed(self) -> None:
        # A recorded system sent again with no owner made the engine's
        # placeholder org unit, and the proposal came back ready with it.
        again = {"systems": [{"system_id": "SYS-GL"}]}
        said = self._propose(again)
        self.assertEqual(said["state"], "nothing_new", said)
        named = self._propose({"org_units": [{"org_unit_id": "ORG-SKETCH", "name": "x"}]})
        self.assertEqual(named["state"], "refused", named)
        mixed = self._propose(dict(NEW_SERVICE, systems=NEW_SERVICE["systems"] + again["systems"]))
        self.assertEqual(mixed["state"], "needs_decision", mixed)
        self.assertEqual(mixed["owner_needed"], ["SYS-CHARGEBACK-ANALYTICS"])
        ready = self._propose(dict(NEW_SERVICE, systems=NEW_SERVICE["systems"] + again["systems"]), owner="ORG-FRAUD")
        self.assertEqual(ready["state"], "ready", ready)
        self.assertNotIn("org_units", ready["adds"])
        self.assertEqual(ready["already_here"], {"systems": ["SYS-GL"]})

    def test_a_recorded_record_is_not_changed_by_a_proposal_and_it_says_so(self) -> None:
        said = self._propose({"systems": [{"system_id": "SYS-GL", "name": "Renamed ledger"}]}, owner="ORG-FRAUD")
        self.assertEqual(said["state"], "refused", said)
        self.assertIn("SYS-GL", said["problems"][0])
        self.assertIn("name", said["problems"][0])

    def test_an_id_that_is_not_an_id_is_refused(self) -> None:
        # A file named for an id with a leading dot is one the loader
        # passes over, so the record was never validated and came back ready.
        for entity_id in (".SYS-HIDDEN", "../../x", "sys lower", 7):
            said = self._propose({"systems": [{"system_id": entity_id, "name": "Hidden"}]}, owner="ORG-FRAUD")
            self.assertEqual(said["state"], "refused", entity_id)
            self.assertIn("id", said["problems"][0])

    def test_a_value_that_is_not_a_value_is_refused(self) -> None:
        for field, value in (("owner_org_id", ["ORG-NOPE"]), ("owner_org_id", 5), ("criticality", ["Bogus"]),
                             ("name", {"a": [1, 2]}), ("tags", [{"a": 1}])):
            record = dict(NEW_SERVICE["systems"][0], **{field: value})
            said = self._propose({"systems": [record]}, owner="ORG-FRAUD")
            self.assertEqual(said["state"], "refused", (field, value, said))
            self.assertIn(field, said["problems"][0])

    def test_an_org_unit_much_like_one_recorded_is_a_decision_too(self) -> None:
        said = self._propose({"org_units": [{"org_unit_id": "ORG-FRAUD-OPS", "name": "Fraud Operations"}]})
        self.assertEqual(said["state"], "needs_decision", said)
        self.assertIn("ORG-FRAUD", [c["id"] for c in said["decide"][0]["candidates"]])

    def test_a_proposed_org_unit_owns_nothing_unless_it_is_said_to(self) -> None:
        records = dict(NEW_SERVICE, org_units=[{"org_unit_id": "ORG-ZETA-GUILD", "name": "Zeta Guild"}])
        said = self._propose(records, new=["ORG-ZETA-GUILD"])
        self.assertEqual(said["state"], "needs_decision", said)
        self.assertEqual(said["owner_needed"], ["SYS-CHARGEBACK-ANALYTICS"])

    def test_what_was_named_new_is_kept_for_whoever_approves(self) -> None:
        near = {"systems": [{"system_id": "SYS-CORE-CARD-LEDGER-PLATFORM", "name": "Core Card Ledger Platform",
                             "company_domain": "Payments"}]}
        said = self._propose(near, owner="ORG-FRAUD", new=["SYS-CORE-CARD-LEDGER-PLATFORM"])
        saved = json.loads(Path(said["file"]).read_text(encoding="utf-8"))
        self.assertEqual(saved["new"], ["SYS-CORE-CARD-LEDGER-PLATFORM"])

    def test_whatever_is_passed_a_call_refuses_and_is_logged(self) -> None:
        log = self.out / "calls.jsonl"
        odd = (("search_catalog", {"query": "ledger", "type": ["systems"]}),
               ("search_catalog", {"query": "ledger", "limit": float("inf")}),
               ("search_catalog", {"query": None}),
               ("draw_view", {"view": ["application-landscape"]}),
               ("impact_of", {"record_id": {"a": 1}}),
               ("propose_change", {"records": NEW_SERVICE, "same": ["a"]}),
               ("propose_change", {"records": NEW_SERVICE, "new": 5}),
               ("propose_change", {"records": {"products": [{"product_id": "PRD-ZZ", "name": "Zz",
                                                             "archetype": "no-such-shape"}]},
                                   "owner": "ORG-FRAUD"}))
        for tool, arguments in odd:
            said = agent.call(self.root, self.out, tool, arguments, log=log)
            self.assertIn(said.get("state"), ("refused", None), (tool, arguments, said))
            # No path of the machine's in what a model is told.
            self.assertNotIn(tempfile.gettempdir(), json.dumps(said), (tool, said))
        self.assertEqual(len(log.read_text(encoding="utf-8").splitlines()), len(odd))


class TestCall(unittest.TestCase):
    def setUp(self) -> None:
        self.out = Path(tempfile.mkdtemp(prefix="aac-agent-"))
        self.addCleanup(remove_scratch, self.out, "aac-agent-")

    def test_every_tool_is_described_for_a_model(self) -> None:
        self.assertEqual(sorted(agent.TOOLS),
                         ["change_diagram", "describe_catalog", "draw_diagram", "draw_view", "impact_of",
                          "make_diagram", "promote_sketch", "propose_change", "read_diagram", "search_catalog", "submit_proposal"])
        self.assertIn("only drawing", agent.TOOLS["change_diagram"])    # a sketch box is said to be one
        self.assertIn("make_diagram", agent.TOOLS["draw_view"])         # where to go to change a picture
        self.assertIn("search_catalog", agent.TOOLS["draw_view"])       # where ids come from
        self.assertIn("pull request", agent.TOOLS["propose_change"])    # nothing is written
        for kind in ("cloud", "er", "uml", "sequence", "process", "flow"):
            self.assertIn("(%s)" % kind, agent.TOOLS["draw_diagram"])
        self.assertIn("replace_edited", agent.TOOLS["change_diagram"])
        for name, words in agent.TOOLS.items():
            self.assertGreater(len(words), 80, name)

    def test_a_refusal_is_a_result_not_an_exception(self) -> None:
        for tool, arguments in (("draw_view", {"view": "quantum-topology"}),
                                ("draw_view", {"viewz": "application-landscape"}),
                                ("draw_view", {"view": "application-landscape", "out_dir": "C:/elsewhere"}),
                                ("search_catalog", "ledger"),
                                ("drop_catalog", {})):
            said = agent.call(seeded_root(), self.out, tool, arguments)
            self.assertEqual(said["state"], "refused", (tool, said))
            self.assertTrue(said["said"])

    def test_a_diagram_is_made_and_changed_through_the_same_door(self) -> None:
        made = agent.call(seeded_root(), self.out, "make_diagram", {"title": "Ledgers", "records": ["SYS-GL"]})
        self.assertEqual(made["state"], "drawn", made)
        changed = agent.call(seeded_root(), self.out, "change_diagram",
                             {"diagram": made["diagram"], "sketch": [{"label": "Ledger Sync"}]})
        self.assertEqual([box["label"] for box in changed["sketch"]], ["Ledger Sync"])
        refused = agent.call(seeded_root(), self.out, "read_diagram", {"diagram": "../x"})
        self.assertEqual(refused["state"], "refused")

    def test_every_call_is_logged_as_a_line(self) -> None:
        log = self.out / "calls.jsonl"
        agent.call(seeded_root(), self.out, "search_catalog", {"query": "ledger"}, log=log)
        agent.call(seeded_root(), self.out, "draw_view", {"view": "quantum-topology"}, log=log)
        lines = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([entry["tool"] for entry in lines], ["search_catalog", "draw_view"])
        self.assertEqual(lines[0]["arguments"], {"query": "ledger"})
        self.assertEqual(lines[1]["result"]["state"], "refused")


if __name__ == "__main__":
    unittest.main()
