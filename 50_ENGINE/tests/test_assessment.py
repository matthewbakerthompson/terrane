"""Tests for capability assessment: the maturity scale and its basis, and the
dimensions the model works out about each capability for the heat maps.

The business repository's method (BA-03 sections 4 and 6, BA-05 sections 2.1
and 5.2) is the contract: maturity is rated by owners on evidence and never
drafted here; coverage, process risk, duplication and investment are facts
the model already holds, worked out each time and never written; a heat map
says one thing at a time.
"""

from __future__ import annotations

import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import assessment, validate  # noqa: E402
from terrane.excel_import import rating_cell  # noqa: E402
from terrane.importer import _render_record  # noqa: E402
from terrane.palette import HEAT, HEAT_EMPTY, ORDINAL, Palette, value_label  # noqa: E402
from terrane.query import resolve  # noqa: E402
from terrane.records import Refused, field_lines, settable_value  # noqa: E402
from terrane.render_excel import estate_sheets, rating_text, workbook_bytes  # noqa: E402
from terrane.model import load  # noqa: E402
from terrane.schema import ENTITY_TYPES, MATURITY_LEVELS, SCALED_FIELDS, maturity_of, rating_of  # noqa: E402

from _fixture import REPO, seeded_model, seeded_views, setup_shared, teardown_shared  # noqa: E402

sys.path.insert(0, str(REPO / "50_ENGINE" / "tools"))
import import_business_layer  # noqa: E402


def setUpModule() -> None:
    setup_shared()


def tearDownModule() -> None:
    teardown_shared()


class TestTheScale(unittest.TestCase):
    """A rating is a whole number from 0 to 5 with the business repository's words."""

    def test_the_words_are_bizbok_free_and_the_index_is_the_level(self) -> None:
        self.assertEqual(MATURITY_LEVELS, ("None", "Initial", "Repeatable", "Defined", "Managed", "Optimized"))
        fields = {f.name: f for f in ENTITY_TYPES["capabilities"].fields}
        self.assertEqual(fields["maturity_level"].scale, MATURITY_LEVELS)
        self.assertIsNone(fields["maturity_level"].enum)
        self.assertTrue(fields["maturity_basis"].extension)
        self.assertEqual(SCALED_FIELDS, {"maturity_level": MATURITY_LEVELS})

    def test_a_rating_is_read_the_same_from_yaml_csv_and_a_cell(self) -> None:
        for value, level in ((0, 0), ("0", 0), (5, 5), ("3", 3), (" 2 ", 2)):
            with self.subTest(value=value):
                self.assertEqual(maturity_of(value), level)
        # YAML reads `yes` as True, and True == 1: not a rating.
        # A superscript three passes str.isdigit() and int() refuses it: it
        # crashed validate, a drawing and a save.
        for value in (True, False, 6, -1, "6", "3.5", 3.0, "Defined", "", None, "\u00b3"):
            with self.subTest(value=value):
                self.assertIsNone(maturity_of(value))

    def test_a_rating_as_a_person_writes_it(self) -> None:
        for value, level in (("3 Defined", 3), ("3 - Defined", 3), ("3-Defined", 3), ("defined", 3), (4, 4)):
            with self.subTest(value=value):
                self.assertEqual(rating_of(value), level)
        # A digit and another level's word is no rating, nor a number with a unit.
        for value in ("4 Defined", "3.7", "5 years", "2 of 5", "\u00b3"):
            with self.subTest(value=value):
                self.assertIsNone(rating_of(value))

    def test_every_writer_writes_a_rating_as_the_number(self) -> None:
        # Every writer quoted digits, so a rating saved from a form or
        # imported from a CSV was the string "3" against an integer schema.
        self.assertEqual(field_lines("maturity_level", "3"), ["maturity_level: 3"])
        self.assertEqual(field_lines("maturity_level", 0), ["maturity_level: 0"])
        self.assertEqual(field_lines("stage_order", "3"), ['stage_order: "3"'])
        lines = _render_record({"capability_id": "CAP-X", "name": "X", "maturity_level": "4"},
                               ENTITY_TYPES["capabilities"])
        self.assertIn("maturity_level: 4", lines)
        # A CSV saved from the workbook says "3 Defined": the same number.
        self.assertEqual(field_lines("maturity_level", "3 Defined"), ["maturity_level: 3"])

    def test_a_workbook_cell_comes_back_as_the_number(self) -> None:
        for text, level in (("3", 3), ("3 Defined", 3), ("3 - Defined", 3), ("defined", 3), ("0 None", 0)):
            with self.subTest(text=text):
                self.assertEqual(rating_cell(text), level)
        # Off the scale stays as written, for validate to name.
        for text in ("12", "3.7", "7 Great", "high", "4 Defined"):
            with self.subTest(text=text):
                self.assertEqual(rating_cell(text), text)
        self.assertEqual(rating_text(3), "3 Defined")
        self.assertEqual(rating_text("0"), "0 None")

    def test_a_rating_is_never_set_on_many_at_once(self) -> None:
        model = seeded_model()
        with self.assertRaises(Refused):
            settable_value(model, "capabilities", "maturity_level", "3")

    def test_the_import_keeps_a_rating_made_here(self) -> None:
        # A rating adopted from a reviewer's workbook lands in the file the
        # business-layer import rewrites; the next import erased it.
        caps = [{"capability_id": "CAP-A"}, {"capability_id": "CAP-B", "maturity_level": "2"}]
        held = {"CAP-A": {"maturity_level": "3", "maturity_basis": "Measured monthly."},
                "CAP-B": {"maturity_level": "4", "maturity_basis": ""}}
        self.assertEqual(import_business_layer.keep_ratings(caps, held), 1)
        self.assertEqual(caps[0], {"capability_id": "CAP-A", "maturity_level": "3", "maturity_basis": "Measured monthly."})
        self.assertEqual(caps[1]["maturity_level"], "2")


class TestTheChecks(unittest.TestCase):
    """Off the scale is an error; a rating without its basis a warning; unrated nothing."""

    def _findings(self, model):
        return [f for f in validate._check_capabilities(model) if f.code.startswith("capability.maturity")]

    def test_an_unrated_map_has_no_finding(self) -> None:
        self.assertEqual(self._findings(seeded_model()), [])

    def test_a_rating_off_the_scale_and_one_without_a_basis(self) -> None:
        model = seeded_model()
        caps = model.all_of("capabilities")
        caps[0]["maturity_level"] = 7
        caps[1]["maturity_level"] = 3
        caps[2]["maturity_level"] = 0
        caps[2]["maturity_basis"] = "Not performed: the bank has no such process today."
        found = Counter((f.severity, f.code) for f in self._findings(model))
        self.assertEqual(found, Counter({("error", "capability.maturity_scale"): 1,
                                         ("warning", "capability.maturity_no_basis"): 1}))


class TestTheDimensions(unittest.TestCase):
    """Each derived dimension, worked out on the seed and held to its definition."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.model = seeded_model()
        cls.worked = assessment.tables(cls.model, list(assessment.DIMENSIONS))
        cls.ids = [str(c["capability_id"]) for c in cls.model.all_of("capabilities")]

    def test_the_words_are_the_palettes_order_and_end_in_the_empty_one(self) -> None:
        for name, dimension in assessment.DIMENSIONS.items():
            with self.subTest(dimension=name):
                if name in assessment.CATEGORICAL:
                    # Six pieces of advice, not one score: no ramp, no order.
                    self.assertNotIn(name, ORDINAL)
                    self.assertNotIn(name, HEAT)
                    continue
                self.assertEqual(tuple(ORDINAL[name]), tuple(dimension.words))
                self.assertIn(name, HEAT)
        self.assertEqual(assessment.EMPTY_WORDS["system_coverage"], "Unmodeled")
        self.assertEqual(assessment.EMPTY_WORDS["assessment"], "Not rated")

    def test_no_field_shares_a_derived_name(self) -> None:
        # A record that carried a derived name would be colored by its own
        # stale copy, and the writers would take it for a field.
        fields = {f.name for t in ENTITY_TYPES.values() for f in t.fields}
        self.assertEqual(fields & set(assessment.DIMENSIONS), set())

    def test_every_capability_has_a_word_in_every_dimension(self) -> None:
        for name, table in self.worked.items():
            with self.subTest(dimension=name):
                self.assertEqual(set(table), set(self.ids))
                self.assertLessEqual(set(table.values()), set(assessment.DIMENSIONS[name].words))

    def _l2_with_one_process(self, model):
        """An L2 capability supported by exactly one process, and that process."""
        supporting = {}
        for row in model.relation_rows("process_supports_capability"):
            supporting.setdefault(str(row["capability_id"]), set()).add(str(row["process_id"]))
        for record in model.all_of("capabilities"):
            processes = supporting.get(str(record["capability_id"]), set())
            if record.get("capability_level") == "L2" and len(processes) == 1:
                return str(record["capability_id"]), next(iter(processes)), supporting
        self.fail("no L2 capability with one process in the seed")

    def test_coverage_says_each_of_its_words(self) -> None:
        model = seeded_model()
        capability, process, supporting = self._l2_with_one_process(model)
        uses = model.relations["process_uses_system"]
        self.assertEqual(assessment.system_coverage(model)[capability], "Full")
        # Every system the process names retired: it names none.
        mine = [r for r in uses if str(r["process_id"]) == process]
        systems = {str(r["system_id"]) for r in mine}
        for record in model.all_of("systems"):
            if str(record["system_id"]) in systems:
                record["status"] = "Retired"
        self.assertEqual(assessment.system_coverage(model)[capability], "None")
        # Its only system the manual one.
        uses.append({"process_id": process, "system_id": assessment.MANUAL_SYSTEM, "role": "Primary"})
        self.assertEqual(assessment.system_coverage(model)[capability], "Manual")
        # Its parent has other processes on live systems: Partial there.
        parent = str(model.get("capabilities", capability)["parent_capability_id"])
        self.assertGreater(len(supporting.get(parent, set()) - {process}), 0)
        self.assertEqual(assessment.system_coverage(model)[parent], "Partial")
        # No live process at all: Unmodeled, a gap in the model.
        model.get("processes", process)["status"] = "Retired"
        self.assertEqual(assessment.system_coverage(model)[capability], "Unmodeled")

    def test_duplication_counts_the_systems_beneath_it_too(self) -> None:
        # BA-05 5.2 counts systems per L1, and a system that realizes only a
        # child realizes part of it.
        live = {str(s["system_id"]) for s in self.model.all_of("systems") if s.get("status") != "Retired"}
        children = {}
        for record in self.model.all_of("capabilities"):
            if record.get("parent_capability_id"):
                children.setdefault(str(record["parent_capability_id"]), []).append(str(record["capability_id"]))

        def tree(capability):
            out = [capability]
            for child in children.get(capability, []):
                out += tree(child)
            return out

        realizing = {}
        for row in self.model.relation_rows("system_realizes_capability"):
            if str(row["system_id"]) in live:
                realizing.setdefault(str(row["capability_id"]), set()).add(str(row["system_id"]))
        rolled_differs = 0
        for capability, word in self.worked["duplication"].items():
            count = len({s for c in tree(capability) for s in realizing.get(c, set())})
            rolled_differs += count != len(realizing.get(capability, set()))
            with self.subTest(capability=capability):
                self.assertEqual(word, ("None", "One", "Two", "Three or more")[min(count, 3)])
        self.assertGreater(rolled_differs, 0)

    def test_the_grid_is_not_rated_until_maturity_is(self) -> None:
        self.assertEqual(set(self.worked["assessment"].values()), {"Not rated"})
        model = seeded_model()
        record = next(c for c in model.all_of("capabilities") if c.get("strategic_importance") == "Differentiating")
        record["maturity_level"] = 1
        self.assertEqual(assessment.assessment(model)[str(record["capability_id"])], "Invest")
        record["maturity_level"] = "4"
        self.assertEqual(assessment.assessment(model)[str(record["capability_id"])], "Protect")
        record["strategic_importance"] = "Parity"
        self.assertEqual(assessment.assessment(model)[str(record["capability_id"])], "Sustain")
        # BA-03 4.3: low is 0 to 2, high 3 to 5.
        record["strategic_importance"] = "Commodity"
        record["maturity_level"] = 2
        self.assertEqual(assessment.assessment(model)[str(record["capability_id"])], "Buy or outsource")
        record["maturity_level"] = 3
        self.assertEqual(assessment.assessment(model)[str(record["capability_id"])], "Rationalize")
        # Rated, with no importance: still not rated.
        record["strategic_importance"] = ""
        self.assertEqual(assessment.assessment(model)[str(record["capability_id"])], "Not rated")

    def test_risk_is_the_highest_of_the_processes(self) -> None:
        model = seeded_model()
        capability, process, _supporting = self._l2_with_one_process(model)
        record = model.get("processes", process)
        for level in ("Low", "Medium", "High"):
            record["risk_level"] = level
            with self.subTest(level=level):
                self.assertEqual(assessment.process_risk(model)[capability], level)
        record["risk_level"] = ""
        self.assertEqual(assessment.process_risk(model)[capability], "Not rated")
        record["status"] = "Retired"
        self.assertEqual(assessment.process_risk(model)[capability], "Unmodeled")

    def test_the_workbook_cells_are_the_tables(self) -> None:
        cells = assessment.cells(self.model)
        some = self.ids[0]
        self.assertEqual(cells[some], {name: self.worked[name][some] for name in assessment.DIMENSIONS})


class TestTheHeatMaps(unittest.TestCase):
    """The six views, their colors and their legends."""

    VIEWS = ("capability-maturity", "capability-coverage", "capability-risk", "capability-duplication",
             "capability-investment", "capability-assessment")

    @classmethod
    def setUpClass(cls) -> None:
        cls.model = seeded_model()
        cls.views = {v.view_id: v for v in seeded_views()}

    def test_each_view_colors_by_one_dimension_and_writes_nothing(self) -> None:
        for view_id in self.VIEWS:
            view = self.views[view_id]
            with self.subTest(view=view_id):
                graph = resolve(self.model, view)
                self.assertTrue(graph.nodes)
                # And `empty_lanes` on the grid, which draws its seven bands.
                self.assertLessEqual(set(view.style), {"color_by", "empty_lanes"})
                for node in graph.nodes:
                    self.assertFalse(set(node.record) & set(assessment.DIMENSIONS))

    def test_the_maturity_map_says_unrated_and_rated_zero_apart(self) -> None:
        # Read through `or "default"`, the integer 0 was falsy and a
        # capability rated None drew as unrated.
        model = seeded_model()
        caps = [c for c in model.all_of("capabilities") if c.get("capability_level") == "L1"]
        caps[0]["maturity_level"] = 0
        caps[1]["maturity_level"] = "3"
        graph = resolve(model, self.views["capability-maturity"])
        keys = {n.key: n.style_key for n in graph.nodes}
        self.assertEqual(keys[str(caps[0]["capability_id"])], "0")
        self.assertEqual(keys[str(caps[1]["capability_id"])], "3")
        self.assertEqual(keys[str(caps[2]["capability_id"])], "default")
        self.assertEqual(value_label("maturity_level", "0"), "0 None")
        self.assertEqual(value_label("maturity_level", "default"), "not rated")

    def test_the_grid_is_importance_against_maturity(self) -> None:
        # Importance as the rows, maturity's low and high as the cells, the
        # unrated below them in their row (the diagram audit, 2026-11-30).
        graph = resolve(self.model, self.views["capability-assessment"])
        self.assertEqual({n.groups[0] for n in graph.nodes}, {"Differentiating", "Essential", "Commodity"})
        self.assertTrue(all(len(n.groups) == 1 for n in graph.nodes))
        self.assertEqual(graph.covers[("Differentiating", "Low maturity (0-2)")],
                         "Invest; no capability here yet")

    def test_every_step_of_a_heat_map_has_its_own_fill_in_every_tone(self) -> None:
        # The ordinal channel spread five tints over the steps, so a rating's
        # 2 and 3 came out one fill; on a tile the fill is the whole channel.
        for tone in ("classic", "stone", "graphite"):
            palette = Palette(None, tone)
            gray = palette.types["default"].fill
            for name in HEAT:
                steps = [v for v in ORDINAL[name] if v not in HEAT_EMPTY]
                fills = [palette.node_style("capabilities", name, v).fill for v in steps]
                with self.subTest(tone=tone, dimension=name):
                    self.assertEqual(len(fills), len(set(fills)))
                    self.assertNotIn(gray, fills)
                    self.assertEqual(palette.node_style("capabilities", name, "default").fill, gray)

    def test_other_dimensions_draw_as_they_did(self) -> None:
        palette = Palette()
        style = palette.node_style("capabilities", "strategic_importance", "Differentiating")
        self.assertEqual((style.fill, style.width), ("#b79bf1", 2.6))

    def test_the_estate_workbook_offers_the_scale_and_the_derived_columns(self) -> None:
        sheets = dict(estate_sheets(self.model))
        header = sheets["capabilities"][0]
        self.assertEqual(header[:3], ["capability_id", "name", "frameworks"])
        self.assertEqual(header[3:3 + len(assessment.COLUMNS)], list(assessment.COLUMNS))
        self.assertIn("maturity_basis", header)
        data = workbook_bytes(estate_sheets(self.model))
        import io
        import zipfile
        archive = zipfile.ZipFile(io.BytesIO(data))
        offered = [n for n in archive.namelist() if b"dataValidation " in archive.read(n)]
        self.assertEqual(len(offered), 1)
        self.assertIn(b"0 None,1 Initial,2 Repeatable,3 Defined,4 Managed,5 Optimized", archive.read(offered[0]))

    def test_an_estate_with_no_frameworks_still_gets_the_derived_columns(self) -> None:
        # The derived cells were copied in only where frameworks were found.
        model = load(REPO / "90_EXAMPLE" / "thurman-health")
        rows = dict(estate_sheets(model))["capabilities"]
        at = rows[0].index("duplication")
        self.assertTrue(all(row[at] for row in rows[1:]))


if __name__ == "__main__":
    unittest.main()
