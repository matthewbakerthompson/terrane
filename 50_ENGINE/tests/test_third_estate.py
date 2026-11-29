"""The third example estate, a manufacturer moving from SAP ECC to S/4HANA.

`90_EXAMPLE/halbrook-flow` is a root of its own -- its model, its views and a
four-kind library of SAP connections -- read with the repository's engine and
library. It is there to show the portfolio fields, the timeline of a
migration and the clean-core checks working on the kind of estate they were
written for, and the tests hold that: the gate passes and says exactly the
findings left on purpose, every interface is of a kind, every view draws, the
lifecycles make a migration that overlaps where it should, and every view but
the clean-core one is a shipped view copied unchanged.
"""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import cli, validate  # noqa: E402
from terrane.connections import kind_of, load_connections  # noqa: E402
from terrane.library import library_roots  # noqa: E402
from terrane.lifecycle import span  # noqa: E402
from terrane.model import load  # noqa: E402
from terrane.query import load_views, resolve  # noqa: E402

from _fixture import REPO, drawable, remove_scratch  # noqa: E402

ESTATE = REPO / "90_EXAMPLE" / "halbrook-flow"

#: The one view written for the estate: neither shipped estate keeps a core
#: clean, so a view of one selects nothing there, which is an error.
OWN_VIEWS = {"clean-core.view.yaml"}

#: What the gate says, all of it meant. Every shipped shape waits for a
#: landing zone, as on an empty model: Halbrook builds nothing on them. The
#: rest are the clean-core findings the migration has left: the portal's
#: direct call around the platform, the plants' replica of the core's
#: tables, and the configuration exits converted into the core.
EXPECTED = {
    ("clean_core.point_to_point", "INT-PORTAL-S4-AVAILABILITY"),
    ("clean_core.point_to_point", "INT-S4-MES-REPLICA"),
    ("clean_core.reach_in", "INT-S4-MES-REPLICA"),
    ("clean_core.in_core", "SYS-S4-VC-EXITS"),
}


class TheManufacturer(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.model = load(ESTATE)
        cls.views = load_views(ESTATE / "30_VIEWS")
        cls.report = validate.run(cls.model, cls.views)

    def test_the_gate_passes(self) -> None:
        self.assertEqual([f.format() for f in self.report.errors], [])

    def test_what_the_gate_says_is_what_was_meant(self) -> None:
        said = {(f.code, f.message.split()[1]) for f in self.report.warnings if f.code != "library.no_landing_zone"}
        self.assertEqual(said, EXPECTED)

    def test_it_is_read_with_the_repositorys_library(self) -> None:
        roots = library_roots(ESTATE)
        self.assertEqual(roots[0].path.resolve(), REPO.resolve())
        self.assertEqual([r.name for r in roots[1:]], ["library"])

    def test_every_interface_is_of_a_kind_and_the_sap_ones_are_its_own(self) -> None:
        kinds = load_connections(ESTATE)
        for kind_id, access in (("released-api", "Published"), ("idoc", "Classic"),
                                ("remote-function-call", "Classic")):
            self.assertEqual(kinds[kind_id].library, "library")
            self.assertEqual(kinds[kind_id].core_access, access)
        for interface in self.model.all_of("interfaces"):
            self.assertIsNotNone(kind_of(interface, kinds), interface["interface_id"])

    def test_the_core_is_kept_clean_and_the_old_one_is_not_asked(self) -> None:
        """ECC is not tagged: the checks are about the core being kept, and
        everything reaching ECC by remote function call is the history the
        migration retires."""
        tagged = [s["system_id"] for s in self.model.all_of("systems") if "clean-core" in self.model.list_of(s, "tags")]
        self.assertEqual(tagged, ["SYS-S4HANA"])
        ecc = {f.message for f in self.report.warnings if "SYS-ECC " in f.message + " "}
        self.assertEqual(ecc, set())

    def test_every_one_leaving_has_somewhere_to_go(self) -> None:
        systems = {s["system_id"]: s for s in self.model.all_of("systems")}
        leaving = {sid for sid, s in systems.items() if s.get("time_disposition") in ("Migrate", "Eliminate")}
        self.assertEqual(leaving, {"SYS-ECC", "SYS-ECC-WARRANTY", "SYS-ECC-REBATES", "SYS-PIPO", "SYS-BW",
                                   "SYS-APO", "SYS-WMS"})
        for sid in leaving:
            self.assertIn(systems[sid].get("successor_system_id"), systems, sid)

    def test_the_migration_overlaps_where_it_should(self) -> None:
        """The old ERP leaves while the new one arrives: ECC phases out in
        the quarter S/4HANA goes live, after it has been phasing in for five,
        and the middleware is gone before ECC is."""
        ecc, s4 = span(self.model.get("systems", "SYS-ECC")), span(self.model.get("systems", "SYS-S4HANA"))
        self.assertEqual(ecc, ("2027-Q3", "2028-Q2"))
        self.assertEqual(s4, ("2026-Q2", "2027-Q3"))
        self.assertEqual(ecc[0], s4[1])
        self.assertLess(span(self.model.get("systems", "SYS-PIPO"))[1], ecc[1])

    def test_every_planned_system_is_delivered_by_a_package(self) -> None:
        codes = {f.code for f in self.report.findings}
        self.assertNotIn("change.unscheduled", codes)
        self.assertNotIn("change.no_decision", codes)
        self.assertNotIn("rationalization.no_exit", codes)

    def test_every_view_draws_something(self) -> None:
        for view in self.views:
            with self.subTest(view=view.view_id):
                drawn = drawable(self.model, view)
                self.assertIsNotNone(drawn, "no subject to draw")
                self.assertTrue(resolve(self.model, drawn).nodes)

    def test_its_views_are_the_shipped_ones_unchanged(self) -> None:
        mine = sorted(p.name for p in (ESTATE / "30_VIEWS").glob("*.view.yaml"))
        extra = {name for name in mine if not (REPO / "30_VIEWS" / name).exists()}
        self.assertEqual(extra, OWN_VIEWS)
        for name in sorted(set(mine) - OWN_VIEWS):
            with self.subTest(view=name):
                self.assertEqual((ESTATE / "30_VIEWS" / name).read_bytes(), (REPO / "30_VIEWS" / name).read_bytes(),
                                 "copy 30_VIEWS/%s over the estate's" % name)

    def test_the_clean_core_view_shows_what_touches_the_core(self) -> None:
        view = next(v for v in self.views if v.view_id == "clean-core")
        graph = resolve(self.model, drawable(self.model, view))
        keys = {n.key for n in graph.nodes}
        self.assertTrue({"SYS-S4HANA", "SYS-INTEGRATION-SUITE", "SYS-EVENT-MESH", "SYS-DISTRIBUTOR-PORTAL",
                         "SYS-MES", "SYS-BTP-WARRANTY", "SYS-S4-VC-EXITS"} <= keys, keys)
        self.assertIn(("SYS-S4-VC-EXITS", "SYS-S4HANA"), {(e.source, e.target) for e in graph.edges})

    def test_it_renders(self) -> None:
        out = Path(tempfile.mkdtemp(prefix="aac-halbrook-"))
        try:
            with redirect_stdout(io.StringIO()):
                code = cli.main(["--root", str(ESTATE), "render", "--view", "clean-core", "--out", str(out)])
            self.assertEqual(code, 0)
            self.assertIn("`library/` adds 4 connection kinds", (out / "INDEX.md").read_text(encoding="utf-8"))
            self.assertTrue((out / "mermaid" / "clean-core--sys-s4hana.mmd").exists())
        finally:
            remove_scratch(out, "aac-halbrook-")


if __name__ == "__main__":
    unittest.main()
