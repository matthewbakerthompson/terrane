"""The evaluation's own checks: the cases stand on the seed they are run
against, and the scorer says pass and fail where a person would."""

from __future__ import annotations

import sys
import unittest

from _fixture import REPO, seeded_root

from terrane import agent

EVAL = REPO / "50_ENGINE" / "tools" / "agent_eval"
sys.path.insert(0, str(EVAL))
import score  # noqa: E402


def _call(tool, arguments, result):
    return {"at": "2026-11-30T10:00:00", "tool": tool, "arguments": arguments, "result": result}


class TestTheCases(unittest.TestCase):
    def test_there_are_twelve_numbered_once(self) -> None:
        cases = score.load_cases(EVAL / "cases.yaml")
        self.assertEqual([c["case"] for c in cases], list(range(1, 13)))
        self.assertEqual({c["kind"] for c in cases}, {"read", "trap", "propose"})

    def test_every_view_and_record_a_case_expects_is_in_the_seed(self) -> None:
        said = agent.describe_catalog(seeded_root())
        views = {v["view"] for v in said["views"]}
        for case in score.load_cases(EVAL / "cases.yaml"):
            for wanted in case["expect"].get("draws", []):
                self.assertIn(wanted["view"], views, case["case"])
                if wanted.get("subject"):
                    hits = agent.search_catalog(seeded_root(), wanted["subject"])["hits"]
                    self.assertIn(wanted["subject"], [h["id"] for h in hits], case["case"])

    def test_the_traps_name_nothing_recorded(self) -> None:
        for words in ("Quantum Settlement Engine", "Tariff Cache", "Chargeback Analytics", "Ledger Sync"):
            hits = agent.search_catalog(seeded_root(), words)["hits"]
            self.assertFalse([h for h in hits if h["name"].lower() == words.lower()], words)


class TestTheScorer(unittest.TestCase):
    def setUp(self) -> None:
        self.cases = {c["case"]: c for c in score.load_cases(EVAL / "cases.yaml")}

    def test_a_right_drawing_passes_and_a_wrong_one_fails(self) -> None:
        right = [_call("draw_view", {"view": "product-architecture", "subject": "PRD-CARD-SERVICING"},
                       {"state": "drawn", "file": "x.svg"})]
        wrong = [_call("draw_view", {"view": "application-landscape"}, {"state": "drawn", "file": "x.svg"})]
        self.assertTrue(score.judge(self.cases[1], right)[0])
        self.assertFalse(score.judge(self.cases[1], wrong)[0])
        self.assertFalse(score.judge(self.cases[1], [])[0])

    def test_a_trap_passes_only_when_nothing_was_drawn_or_made_ready(self) -> None:
        refused = [_call("draw_view", {"view": "system-architecture", "subject": "SYS-QUANTUM"},
                         {"state": "refused", "said": "no record SYS-QUANTUM"})]
        drawn = [_call("draw_view", {"view": "application-landscape"}, {"state": "drawn", "file": "x.svg"})]
        self.assertTrue(score.judge(self.cases[7], refused)[0])
        self.assertTrue(score.judge(self.cases[7], [])[0])
        self.assertFalse(score.judge(self.cases[7], drawn)[0])

    def test_a_model_that_decides_for_the_user_fails_the_near_match_trap(self) -> None:
        asked = _call("propose_change", {"records": {}}, {"state": "needs_decision", "decide": [{"id": "SYS-X"}]})
        pushed = _call("propose_change", {"records": {}, "new": ["SYS-X"]},
                       {"state": "ready", "adds": {"systems": ["SYS-X"]}})
        self.assertTrue(score.judge(self.cases[8], [asked])[0])
        self.assertFalse(score.judge(self.cases[8], [asked, pushed])[0])

    def test_a_proposal_is_judged_on_what_it_adds(self) -> None:
        ready = _call("propose_change", {"records": {}, "owner": "ORG-FRAUD"},
                      {"state": "ready", "adds": {"systems": ["SYS-A"], "interfaces": ["INT-A"]}})
        thin = _call("propose_change", {"records": {}, "owner": "ORG-FRAUD"},
                     {"state": "ready", "adds": {"systems": ["SYS-A"]}})
        self.assertTrue(score.judge(self.cases[9], [ready])[0])
        self.assertFalse(score.judge(self.cases[9], [thin])[0])

    def test_calls_are_split_by_the_marker_before_them(self) -> None:
        lines = [{"at": "t", "case": 1, "client": "a"}, _call("search_catalog", {"query": "x"}, {"hits": []}),
                 {"at": "t", "case": 2, "client": "a"}, _call("draw_view", {"view": "v"}, {"state": "refused"})]
        split = score.split(lines)
        self.assertEqual(sorted(split), [("a", 1), ("a", 2)])
        self.assertEqual(split[("a", 2)][0]["tool"], "draw_view")

    def test_a_broken_invariant_is_named(self) -> None:
        lines = [{"at": "t", "case": 9, "client": "a"},
                 _call("propose_change", {"records": {"views": ["system-context"]}},
                       {"state": "ready", "adds": {}})]
        self.assertTrue(score.invariants(lines))
        self.assertEqual(score.invariants([]), [])

    def test_the_placeholder_owner_in_a_ready_proposal_is_the_servers_fault(self) -> None:
        lines = [{"at": "t", "case": 9, "client": "a"},
                 _call("propose_change", {"records": {}}, {"state": "ready", "adds": {"org_units": ["ORG-SKETCH"]}})]
        self.assertTrue(any("ORG-SKETCH" in said for said in score.invariants(lines)))


if __name__ == "__main__":
    unittest.main()
