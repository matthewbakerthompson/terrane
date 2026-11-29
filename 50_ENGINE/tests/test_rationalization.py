"""Tests for lifecycle and rationalization on systems.

A portfolio review ends in a decision per system -- invest, tolerate, migrate,
eliminate -- and the decisions that go wrong are the ones nobody scheduled.
The tests hold three things: a system's lifecycle places it on a timeline the
same way in every picture, and only on a timeline that asks for systems; the
gates name the leaving system with no way out, and nothing that has one; and
the fields keep LeanIX's scales, so a portfolio kept there maps across.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import validate  # noqa: E402
from terrane.lifecycle import LIFECYCLE_FIELDS, included_types, placed, span  # noqa: E402
from terrane.query import resolve  # noqa: E402
from terrane.render_mermaid import _timeline_tasks, render_timeline_markdown  # noqa: E402
from terrane.schema import ENTITY_TYPES, FUNCTIONAL_FIT, TECHNICAL_FIT, TIME_DISPOSITIONS, field_map  # noqa: E402

from _fixture import seeded_model, seeded_views, setup_shared, teardown_shared  # noqa: E402


def setUpModule() -> None:
    setup_shared()


def tearDownModule() -> None:
    teardown_shared()


def _views() -> dict:
    return {view.view_id: view for view in seeded_views()}


class TestTheFields(unittest.TestCase):
    def test_they_are_extensions_on_systems_in_leanix_terms(self) -> None:
        fields = field_map(ENTITY_TYPES["systems"])
        for name in LIFECYCLE_FIELDS + ("functional_fit", "technical_fit", "time_disposition", "successor_system_id"):
            with self.subTest(field=name):
                self.assertTrue(fields[name].extension)
        # LeanIX's four-point scales, best first, under readable names: its
        # `perfect` and `fullyAppropriate` are Perfect and Fully appropriate.
        self.assertEqual(fields["functional_fit"].enum, FUNCTIONAL_FIT)
        self.assertEqual(FUNCTIONAL_FIT, ("Perfect", "Appropriate", "Insufficient", "Unreasonable"))
        self.assertEqual(TECHNICAL_FIT, ("Fully appropriate", "Adequate", "Unreasonable", "Inappropriate"))
        self.assertEqual(set(TIME_DISPOSITIONS), {"Tolerate", "Invest", "Migrate", "Eliminate"})
        self.assertEqual(fields["successor_system_id"].ref, "systems")


class TestSpan(unittest.TestCase):
    """Where a record's bar runs, read from the record alone."""

    def test_a_work_package_is_placed_by_its_dates_as_written(self) -> None:
        self.assertEqual(span({"start_date": "2026-Q1", "end_date": "2026-Q3"}), ("2026-Q1", "2026-Q3"))
        # Not a quarter is the validator's to name, and the timeline skips it
        # as it did before systems had a lifecycle.
        self.assertEqual(span({"start_date": "soon", "end_date": "2026-Q3"}), ("soon", "2026-Q3"))

    def test_a_whole_life_runs_from_phase_in_to_end_of_life(self) -> None:
        record = {"lifecycle_phase_in": "2026-Q1", "lifecycle_active": "2027-Q3",
                  "lifecycle_phase_out": "2033-Q1", "lifecycle_end_of_life": "2034-Q4"}
        self.assertEqual(span(record), ("2026-Q1", "2034-Q4"))

    def test_a_departure_alone_runs_from_phase_out(self) -> None:
        """A twenty-year-old go-live is not needed to draw the leaving, and a
        grid of quarters from 2004 would be a picture of 2004."""
        record = {"lifecycle_phase_out": "2028-Q3", "lifecycle_end_of_life": "2030-Q4"}
        self.assertEqual(span(record), ("2028-Q3", "2030-Q4"))

    def test_an_arrival_alone_runs_to_go_live(self) -> None:
        self.assertEqual(span({"lifecycle_phase_in": "2026-Q2", "lifecycle_active": "2027-Q1"}),
                         ("2026-Q2", "2027-Q1"))

    def test_nothing_backwards_and_nothing_malformed_is_drawn(self) -> None:
        self.assertEqual(span({"lifecycle_phase_out": "2030-Q1", "lifecycle_end_of_life": "2028-Q1"}), ("", ""))
        self.assertEqual(span({"lifecycle_phase_out": "2028", "lifecycle_end_of_life": "2028-07-01"}), ("", ""))
        self.assertEqual(span({"name": "No dates"}), ("", ""))

    def test_a_lifecycle_counts_only_where_asked(self) -> None:
        record = {"lifecycle_phase_out": "2028-Q3", "lifecycle_end_of_life": "2030-Q4"}
        self.assertEqual(span(record, by_lifecycle=False), ("", ""))


class TestTheGates(unittest.TestCase):
    """Each check fires on the thing it names, and on nothing else."""

    def _findings(self, model, code: str) -> list:
        return [f for f in validate.run(model).findings if f.code == code]

    def _system(self, model, system_id: str) -> dict:
        return model.entities["systems"][system_id]

    def test_the_seeded_ledger_is_leaving_with_no_way_out(self) -> None:
        """Deliberate in the sample: the board agreed the mainframe ledger
        moves, and nothing says to what or when."""
        found = self._findings(seeded_model(), "rationalization.no_exit")
        self.assertEqual([f.message.split()[1] for f in found], ["SYS-CORE-LEDGER"])
        self.assertIn("Migrate", found[0].message)

    def test_a_successor_or_a_work_package_is_a_way_out(self) -> None:
        model = seeded_model()
        self._system(model, "SYS-CORE-LEDGER")["successor_system_id"] = "SYS-AUTH-SWITCH"
        self.assertEqual(self._findings(model, "rationalization.no_exit"), [])

        model = seeded_model()
        model.relations.setdefault("work_package_affects_system", []).append(
            {"work_package_id": "WP-REG-REPORTING", "system_id": "SYS-CORE-LEDGER", "effect": "Changes"})
        self.assertEqual(self._findings(model, "rationalization.no_exit"), [])

    def test_a_system_already_retired_needs_no_exit(self) -> None:
        model = seeded_model()
        self._system(model, "SYS-CORE-LEDGER")["status"] = "Retired"
        self.assertEqual(self._findings(model, "rationalization.no_exit"), [])

    def test_tolerate_and_invest_are_not_asked_for_one(self) -> None:
        model = seeded_model()
        self._system(model, "SYS-CORE-LEDGER")["time_disposition"] = "Tolerate"
        self.assertEqual(self._findings(model, "rationalization.no_exit"), [])

    def test_a_successor_that_is_itself_or_retired_is_reported(self) -> None:
        model = seeded_model()
        self._system(model, "SYS-CORE-LEDGER")["successor_system_id"] = "SYS-CORE-LEDGER"
        self.assertIn("names itself", self._findings(model, "rationalization.successor")[0].message)

        model = seeded_model()
        self._system(model, "SYS-STATEMENTS")["successor_system_id"] = "SYS-CRM"
        self._system(model, "SYS-CRM")["status"] = "Retired"
        self.assertIn("which is retired", self._findings(model, "rationalization.successor")[0].message)

    def test_a_lifecycle_that_is_not_quarters_is_reported_and_not_compared(self) -> None:
        model = seeded_model()
        self._system(model, "SYS-STATEMENTS")["lifecycle_phase_out"] = "2027-07-01"
        found = self._findings(model, "lifecycle.quarter")
        self.assertEqual(len(found), 1)
        self.assertIn("lifecycle_phase_out", found[0].message)
        self.assertEqual(self._findings(model, "lifecycle.order"), [])

    def test_a_phase_out_of_order_is_named_once(self) -> None:
        """Each phase is compared with the one recorded before it, so one
        slip is one finding rather than one per phase after it."""
        model = seeded_model()
        system = self._system(model, "SYS-STATEMENTS")
        system["lifecycle_phase_in"] = "2029-Q1"
        system["lifecycle_active"] = "2029-Q3"
        found = self._findings(model, "lifecycle.order")
        self.assertEqual(len(found), 1)
        self.assertIn("phase out in 2027-Q3, before its active in 2029-Q3", found[0].message)

    def test_it_is_silent_in_a_model_that_has_assessed_nothing(self) -> None:
        model = seeded_model()
        for record in model.entities["systems"].values():
            for name in ("time_disposition", "successor_system_id") + LIFECYCLE_FIELDS:
                record.pop(name, None)
        codes = {f.code for f in validate.run(model).findings}
        self.assertFalse({c for c in codes if c.startswith(("rationalization.", "lifecycle."))})


class TestTheViews(unittest.TestCase):
    def test_the_time_map_has_the_four_boxes_the_sample_uses(self) -> None:
        graph = resolve(seeded_model(), _views()["rationalization-map"])
        self.assertEqual([g[0] for g in graph.groups], ["Eliminate", "Invest", "Migrate", "Tolerate"])
        self.assertIn("SYS-CREDIT-BUREAU", {n.record["system_id"] for n in graph.nodes
                                            if n.record.get("time_disposition") == "Tolerate"})

    def test_the_report_says_what_takes_over(self) -> None:
        graph = resolve(seeded_model(), _views()["rationalization"])
        keys = {n.key for n in graph.nodes}
        self.assertTrue({"SYS-STATEMENTS", "SYS-CORE-LEDGER", "SYS-DOC"} <= keys)
        self.assertIn(("SYS-STATEMENTS", "SYS-DOC"), {(e.source, e.target) for e in graph.edges})

    def test_the_lifecycle_timeline_draws_the_departures_and_lists_the_successor(self) -> None:
        graph = resolve(seeded_model(), _views()["lifecycle-timeline"])
        bars = {node.key: (start, end) for _section, node, start, end in _timeline_tasks(graph)}
        self.assertEqual(bars["SYS-CORE-LEDGER"], ("2028-07-01", "2030-12-31"))
        self.assertEqual(bars["SYS-STATEMENTS"], ("2027-07-01", "2028-06-30"))
        self.assertNotIn("SYS-DOC", bars)
        page = render_timeline_markdown(graph)
        self.assertIn("| 2028-Q3 | 2030-Q4 |", page)
        self.assertIn("Document management and archive (succeeded by)", page)

    def test_the_roadmap_keeps_its_systems_under_the_work_that_lands_them(self) -> None:
        """A system the roadmap reaches is listed under its package, however
        its lifecycle is dated: the roadmap includes work packages by name and
        reaches systems, and only what a timeline includes is placed by a
        lifecycle."""
        model = seeded_model()
        model.entities["systems"]["SYS-AUTH-SWITCH"].update(
            {"lifecycle_phase_out": "2027-Q1", "lifecycle_end_of_life": "2027-Q4"})
        view = _views()["change-roadmap"]
        self.assertEqual(included_types(view), frozenset({"work_packages"}))
        graph = resolve(model, view)
        self.assertEqual({n.entity_type for _s, n, _a, _b in _timeline_tasks(graph)}, {"work_packages"})
        switch = next(n for n in graph.nodes if n.key == "SYS-AUTH-SWITCH")
        self.assertEqual(placed(view, "systems", switch.record), ("", ""))


if __name__ == "__main__":
    unittest.main()
