"""A diagram an agent makes: a draft in the canvas's own format, kept
beside the estate and never in it, changed by chat and by hand alike,
with boxes that are only drawing until someone proposes them."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from _fixture import Sandbox, remove_scratch, seeded_root

from terrane import agent, agent_diagram
from terrane.loader import read_data_file
from terrane.query import parse_view
from terrane.sketch import yaml_text


class _Out(unittest.TestCase):
    def setUp(self) -> None:
        self.out = Path(tempfile.mkdtemp(prefix="aac-diagram-"))
        self.addCleanup(remove_scratch, self.out, "aac-diagram-")
        self.root = seeded_root()

    def _file(self, diagram: str) -> dict:
        return read_data_file(self.out / "diagrams" / ("%s.view.yaml" % diagram))


class TestMakeADiagram(_Out):
    def test_a_view_of_one_record_becomes_a_diagram_that_can_be_changed(self) -> None:
        before = sorted(p.name for p in (self.root / "30_VIEWS").iterdir())
        made = agent_diagram.make_diagram(self.root, self.out, "Card Servicing as I see it",
                                          view="product-architecture", subject="PRD-CARD-SERVICING")
        self.assertEqual(made["state"], "drawn", made)
        self.assertRegex(made["diagram"], r"^draft-card-servicing-as-i-see-it-[0-9a-f]{6}$")
        self.assertTrue(Path(made["file"]).read_text(encoding="utf-8").lstrip().startswith("<svg"))
        self.assertEqual(Path(made["file"]).parent, self.out / "diagrams")
        data = self._file(made["diagram"])
        # The canvas's own format: the records pinned, drawn as the view drew them.
        parse_view(dict(data), Path("draft"))
        self.assertIn("SYS-CARDSVC-API", data["scope"]["pin"])
        self.assertEqual(len(data["scope"]["pin"]), len(made["records"]))
        self.assertEqual(data["title"], "Card Servicing as I see it")
        self.assertNotIn("places", data)
        # And nothing of it in the estate.
        self.assertEqual(sorted(p.name for p in (self.root / "30_VIEWS").iterdir()), before)

    def test_a_diagram_of_records_named_one_by_one(self) -> None:
        made = agent_diagram.make_diagram(self.root, self.out, "Ledgers", records=["SYS-GL", "SYS-CORE-LEDGER"])
        self.assertEqual(made["records"], ["SYS-GL", "SYS-CORE-LEDGER"])
        self.assertIn("General ledger", Path(made["file"]).read_text(encoding="utf-8"))

    def test_what_is_not_recorded_cannot_be_pinned(self) -> None:
        with self.assertRaises(agent.AgentError) as caught:
            agent_diagram.make_diagram(self.root, self.out, "Ledgers", records=["SYS-GL", "SYS-QUANTUM"])
        self.assertIn("SYS-QUANTUM", str(caught.exception))
        self.assertIn("sketch", str(caught.exception))       # where a thing nobody recorded can go
        for bad in ({}, {"view": "quantum-topology"}, {"view": "product-architecture"},
                    {"records": "SYS-GL"}, {"records": [7]}):
            with self.assertRaises(agent.AgentError):
                agent_diagram.make_diagram(self.root, self.out, "X", **bad)
        with self.assertRaises(agent.AgentError):
            agent_diagram.make_diagram(self.root, self.out, "", records=["SYS-GL"])
        self.assertFalse((self.out / "diagrams").exists() and list((self.out / "diagrams").iterdir()))

    def test_the_panel_is_given_the_drawing_itself(self) -> None:
        # A page in a chat has no network and no disk: the drawing goes to it as text.
        made = agent_diagram.make_diagram(self.root, self.out, "Ledgers", records=["SYS-GL", "SYS-CORE-LEDGER"])
        panel = agent_diagram.diagram_panel(self.root, self.out, made["diagram"])
        self.assertEqual(panel["records"], ["SYS-GL", "SYS-CORE-LEDGER"])
        self.assertTrue(panel["svg"].lstrip().startswith("<svg"))
        self.assertIn('data-id="SYS-GL"', panel["svg"])
        self.assertNotIn("@font-face", panel["svg"])       # a face the page may not load, and 120 KB of it
        self.assertNotIn("<script", panel["svg"].lower())

    def test_a_diagram_that_is_not_one_of_these_is_refused(self) -> None:
        for bad in ("draft-nothing-000000", "../../x", "application-landscape", "", 7):
            with self.assertRaises(agent.AgentError):
                agent_diagram.read_diagram(self.root, self.out, bad)


class TestChangeADiagram(_Out):
    def setUp(self) -> None:
        super().setUp()
        self.diagram = agent_diagram.make_diagram(self.root, self.out, "Ledgers",
                                                  records=["SYS-GL", "SYS-CORE-LEDGER"])["diagram"]

    def _change(self, **what) -> dict:
        return agent_diagram.change_diagram(self.root, self.out, self.diagram, **what)

    def test_records_are_added_and_taken_off_and_the_title_changed(self) -> None:
        said = self._change(add=["SYS-RECON"], remove=["SYS-GL"], title="Ledger and reconciliation")
        self.assertEqual(said["records"], ["SYS-CORE-LEDGER", "SYS-RECON"])
        self.assertEqual(said["title"], "Ledger and reconciliation")
        self.assertEqual(self._file(self.diagram)["scope"]["pin"], ["SYS-CORE-LEDGER", "SYS-RECON"])
        with self.assertRaises(agent.AgentError):
            self._change(add=["SYS-QUANTUM"])
        with self.assertRaises(agent.AgentError) as caught:
            self._change(remove=["SYS-GL"])
        self.assertIn("not on", str(caught.exception))

    def test_a_sketch_box_is_drawn_and_said_to_be_only_a_drawing(self) -> None:
        said = self._change(sketch=[{"label": "Quantum Settlement Engine"}, {"label": "A note", "role": "note"}])
        keys = [box["key"] for box in said["sketch"]]
        self.assertEqual(len(keys), 2)
        self.assertTrue(all(box["in_catalog"] is False for box in said["sketch"]))
        svg = Path(said["file"]).read_text(encoding="utf-8")
        self.assertIn('data-key="%s"' % keys[0], svg)
        self.assertIn("Quantum", svg[svg.index('data-key="%s"' % keys[0]):][:4000])     # its label, wrapped
        # Under the drawing and beside each other, not on top of it or of one another.
        boxes = {a["key"]: a for a in self._file(self.diagram)["annotations"]}
        self.assertGreater(boxes[keys[0]]["at"][1], 0)
        self.assertGreater(boxes[keys[1]]["at"][0], boxes[keys[0]]["at"][0] + boxes[keys[0]]["size"][0])
        self.assertIn("not in the catalog", said["said"])

    def test_a_sketch_line_joins_a_box_to_a_record_and_goes_with_the_box(self) -> None:
        key = self._change(sketch=[{"label": "Quantum Settlement Engine"}])["sketch"][0]["key"]
        said = self._change(connect=[{"from": key, "to": "SYS-CORE-LEDGER", "label": "settles"}])
        self.assertEqual(said["lines"], [{"key": said["lines"][0]["key"], "from": key, "to": "SYS-CORE-LEDGER",
                                          "label": "settles"}])
        for ends in ({"from": key, "to": "SYS-QUANTUM"}, {"from": "sk-99", "to": "SYS-GL"}, {"from": key}):
            with self.assertRaises(agent.AgentError):
                self._change(connect=[ends])
        gone = self._change(remove_sketch=[key])
        self.assertEqual(gone["sketch"], [])
        self.assertEqual(gone["lines"], [])
        with self.assertRaises(agent.AgentError):
            self._change(remove_sketch=[key])

    def test_a_box_and_the_line_to_it_are_drawn_in_one_asking(self) -> None:
        # Two models of two, given the tools, named the box themselves and
        # joined it in the same call; the name was dropped and the line refused.
        said = self._change(sketch=[{"key": "qse", "label": "Quantum Settlement Engine"}],
                            connect=[{"from": "SYS-CORE-LEDGER", "to": "qse"}])
        self.assertEqual([box["key"] for box in said["sketch"]], ["qse"])
        self.assertEqual([(line["from"], line["to"]) for line in said["lines"]], [("SYS-CORE-LEDGER", "qse")])
        # By its label too, which is what a person would call it.
        more = self._change(sketch=[{"label": "Tariff Cache"}],
                            connect=[{"from": "Tariff Cache", "to": "Quantum Settlement Engine"}])
        ends = {(line["from"], line["to"]) for line in more["lines"]}
        self.assertIn((more["sketch"][1]["key"], "qse"), ends)
        # A key that is taken, or is a record's id, or is no key, is not taken on trust.
        for key in ("qse", "SYS-GL", "../x", 7):
            with self.assertRaises(agent.AgentError):
                self._change(sketch=[{"key": key, "label": "Another"}])

    def test_what_a_person_did_on_the_canvas_is_read_back(self) -> None:
        # The canvas writes the same file: a box moved, a note added by hand.
        path = self.out / "diagrams" / ("%s.view.yaml" % self.diagram)
        data = read_data_file(path)
        data["annotations"] = [{"key": "hand-1", "role": "note", "label": "Ask finance", "at": [10, 300],
                                "size": [200, 60]}]
        data["positions"] = {"SYS-GL": [400, 40]}
        # Written as the canvas writes it. This wrote JSON once, which PyYAML
        # reads as YAML and the reader the package carries does not, so it
        # passed here and failed where PyYAML is not installed.
        path.write_text(yaml_text(data), encoding="utf-8")
        read = agent_diagram.read_diagram(self.root, self.out, self.diagram)
        self.assertEqual([box["label"] for box in read["sketch"]], ["Ask finance"])
        self.assertIn("Ask finance", Path(read["file"]).read_text(encoding="utf-8"))
        kept = self._change(add=["SYS-RECON"])
        self.assertEqual(self._file(self.diagram)["positions"], {"SYS-GL": [400, 40]})
        self.assertEqual([box["key"] for box in kept["sketch"]], ["hand-1"])


class TestPromoteASketch(unittest.TestCase):
    def setUp(self) -> None:
        self.out = Path(tempfile.mkdtemp(prefix="aac-diagram-"))
        self.addCleanup(remove_scratch, self.out, "aac-diagram-")

    def test_a_sketch_box_is_proposed_and_becomes_the_record_once_it_is_in_the_catalog(self) -> None:
        with Sandbox(seed=True) as root:
            diagram = agent_diagram.make_diagram(root, self.out, "Chargebacks", records=["SYS-CORE-LEDGER"])["diagram"]
            box = agent_diagram.change_diagram(root, self.out, diagram, sketch=[{"label": "Chargeback Analytics"}])
            key = box["sketch"][0]["key"]
            agent_diagram.change_diagram(root, self.out, diagram, connect=[{"from": key, "to": "SYS-CORE-LEDGER"}])
            asked = agent_diagram.promote_sketch(root, self.out, diagram, key, fields={"company_domain": "Payments"})
            self.assertEqual(asked["state"], "needs_decision", asked)       # nobody said who owns it
            ready = agent_diagram.promote_sketch(root, self.out, diagram, key, fields={"company_domain": "Payments"},
                                                 owner="ORG-FRAUD")
            self.assertEqual(ready["state"], "ready", ready)
            self.assertEqual(ready["adds"]["systems"], ["SYS-CHARGEBACK-ANALYTICS"])
            # The line it was drawn with is proposed as the connection it stands for.
            self.assertEqual(len(ready["adds"]["interfaces"]), 1)
            # Still a sketch on the diagram, and said to be waiting.
            waiting = agent_diagram.read_diagram(root, self.out, diagram)
            self.assertEqual(waiting["sketch"][0]["proposal"], ready["proposal"])
            self.assertEqual(waiting["records"], ["SYS-CORE-LEDGER"])
            # Approved and merged: the proposal's records are in the catalog now.
            saved = json.loads(Path(ready["file"]).read_text(encoding="utf-8"))
            from terrane.join import join_estate

            join_estate(saved["records"], root, owner="ORG-FRAUD")
            after = agent_diagram.read_diagram(root, self.out, diagram)
            self.assertEqual(after["sketch"], [])
            self.assertEqual(after["lines"], [])
            self.assertEqual(after["records"], ["SYS-CORE-LEDGER", "SYS-CHARGEBACK-ANALYTICS"])

    def test_only_a_box_can_be_promoted_and_only_to_a_type_there_is(self) -> None:
        root = seeded_root()
        diagram = agent_diagram.make_diagram(root, self.out, "Ledgers", records=["SYS-GL"])["diagram"]
        key = agent_diagram.change_diagram(root, self.out, diagram, sketch=[{"label": "Ledger Sync"}])["sketch"][0]["key"]
        with self.assertRaises(agent.AgentError):
            agent_diagram.promote_sketch(root, self.out, diagram, "sk-99")
        said = agent_diagram.promote_sketch(root, self.out, diagram, key, type="microservices", owner="ORG-FRAUD")
        self.assertEqual(said["state"], "refused", said)
        self.assertIn("microservices", said["problems"][0])


if __name__ == "__main__":
    unittest.main()
