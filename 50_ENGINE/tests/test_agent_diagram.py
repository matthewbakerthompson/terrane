"""A diagram an agent makes: a draft in the canvas's own format, kept
beside the estate and never in it, changed by chat and by hand alike,
with boxes that are only drawing until someone proposes them."""

from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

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


class _Page:
    """The headless page, as `terrane.draw_text.draw` is seen from here: it
    takes off what the old text drew, draws a box for each name and saves,
    with the keys and without the hashes."""

    def __init__(self, out: Path, *labels: str, keys=(), reply=None, saves: bool = True, frame: bool = False) -> None:
        self.out, self.saves, self.reply, self.frame = out, saves, reply, frame
        self.labels = labels or ("users", "orders")
        self.keys = list(keys)
        self.calls = []

    def __call__(self, draft_id: str, text: str, kind: str):
        self.calls.append((draft_id, text, kind))
        keys = self.keys or ["t-%d" % (n + 1) for n in range(len(self.labels))]
        if self.saves:
            data = read_data_file(self.out / "diagrams" / ("%s.view.yaml" % draft_id))
            old = set(data["from_text"]["keys"])
            own = [a for a in data.get("annotations") or [] if a["key"] not in old
                   and not old & {a.get("from"), a.get("to")} and not old & set(a.get("in") or [])]
            own += [{"key": key, "role": "frame" if self.frame and not n else "shape", "label": label,
                     "at": [n * 240, 0], "size": [180, 64]} for n, (key, label) in enumerate(zip(keys, self.labels))]
            data["annotations"] = own
            data["from_text"] = {"text": text, "kind": kind or "er", "keys": keys}
            data.setdefault("drawing", kind or "er")
            agent_diagram._write(self.out, data)
        return self.reply if self.reply is not None else {"keys": keys, "kind": kind or "er", "reads": "er"}


_LOST = {"error": "The diagram was not drawn in 30 seconds.", "unreachable": True}


class _Text(_Out):
    def _draw(self, drawer, title: str = "Orders", text: str = "users { id string pk }", kind: str = "er") -> dict:
        return agent_diagram.draw_diagram(self.root, self.out, title, text, kind, drawer=drawer)

    def _made(self, **how) -> str:
        return self._draw(_Page(self.out, **how))["diagram"]

    def _change(self, diagram: str, drawer=None, **what) -> dict:
        return agent_diagram.change_diagram(self.root, self.out, diagram, drawer=drawer, **what)

    def _bytes(self, diagram: str) -> bytes:
        return (self.out / "diagrams" / ("%s.view.yaml" % diagram)).read_bytes()

    def _by_hand(self, diagram: str, change) -> None:
        data = self._file(diagram)
        change(data)
        agent_diagram._write(self.out, data)

    def _drafts(self) -> list:
        folder = self.out / "diagrams"
        return sorted(p.name for p in folder.glob("*.view.yaml")) if folder.is_dir() else []


class TestADiagramFromText(_Text):
    def test_a_diagram_from_text(self) -> None:
        got = self._draw(_Page(self.out))
        self.assertEqual((got["state"], got["drawn"], got["kind"], got["text"]),
                         ("drawn", True, "er", "users { id string pk }"))
        self.assertIn("nothing on it is in the catalog", got["said"])
        self.assertEqual((got["records"], got["sketch"], got["lines"]), ([], [], []))
        self.assertIn("orders", Path(got["file"]).read_text(encoding="utf-8"))
        kept = self._file(got["diagram"])
        self.assertEqual(kept["rev"], 1)
        self.assertNotIn("scope", kept)
        self.assertNotIn("pending", kept["from_text"])
        self.assertEqual(sorted(kept["from_text"]["drawn"]), ["t-1", "t-2"])
        for hashed in kept["from_text"]["drawn"].values():
            self.assertRegex(hashed, r"^[0-9a-f]{12}$")
        read = agent_diagram.read_diagram(self.root, self.out, got["diagram"])
        self.assertEqual((read["drawn"], read["edited"], read["kind"], read["text"]),
                         (True, False, "er", "users { id string pk }"))

    def test_a_refused_text_leaves_no_draft(self) -> None:
        refusal = {"error": "line 2: a class has no name"}
        got = self._draw(_Page(self.out, saves=False, reply=refusal))
        self.assertEqual((got["state"], got["said"]), ("refused", "line 2: a class has no name"))
        self.assertEqual(self._drafts(), [])

    def test_the_wrong_kind_is_refused_with_both_named(self) -> None:
        mismatch = {"error": "The text reads as a sequence diagram, and an entity relationship diagram was asked for.",
                    "reads": "sequence", "asked": "er"}
        page = _Page(self.out, saves=False, reply=mismatch)
        got = self._draw(page)
        self.assertEqual(page.calls[0][2], "er")
        self.assertEqual(got["state"], "refused")
        self.assertIn("sequence diagram", got["said"])
        self.assertIn("entity relationship diagram", got["said"])
        self.assertEqual(self._drafts(), [])

    def test_a_drawer_that_breaks_leaves_no_draft(self) -> None:
        def broken(draft_id, text, kind):
            raise OSError("no port")

        with self.assertRaises(OSError):
            self._draw(broken)
        self.assertEqual(self._drafts(), [])

    def test_without_a_browser_the_text_is_kept_for_the_persons(self) -> None:
        for drawer in (None, lambda draft_id, text, kind: None, _Page(self.out, saves=False, reply=dict(_LOST))):
            got = self._draw(drawer)
            self.assertEqual((got["state"], got["drawn"], got["text"]), ("drawn", False, "users { id string pk }"))
            self.assertNotIn("file", got)
            self.assertIn("browser draws it", got["said"])
            kept = self._file(got["diagram"])["from_text"]
            self.assertEqual((kept["pending"], kept["keys"]), (True, []))
            read = agent_diagram.read_diagram(self.root, self.out, got["diagram"])
            self.assertEqual((read["drawn"], read["edited"]), (False, False))
            self.assertEqual(agent_diagram.diagram_panel(self.root, self.out, got["diagram"])["svg"], "")
        self.assertIn("not drawn in 30 seconds", got["said"])

    def test_a_page_that_saved_before_it_ran_out_of_time_has_drawn(self) -> None:
        got = self._draw(_Page(self.out, reply=dict(_LOST)))
        self.assertTrue(got["drawn"])
        self.assertIn("drawn", self._file(got["diagram"])["from_text"])
        changed = self._change(got["diagram"], _Page(self.out, "carts", reply=dict(_LOST)), text="carts { id }")
        self.assertEqual((changed["state"], changed["drawn"]), ("drawn", True))
        self.assertEqual([a["label"] for a in self._file(got["diagram"])["annotations"]], ["carts"])

    def test_new_text_replaces_the_old(self) -> None:
        diagram = self._made()
        page = _Page(self.out, "users", "orders", "carts", keys=["t-3", "t-4", "t-5"])
        got = self._change(diagram, page, text="carts { id string pk }", title="Carts")
        self.assertEqual((got["state"], got["drawn"], got["title"]), ("drawn", True, "Carts"))
        self.assertEqual(page.calls[0][2], "er")
        kept = self._file(diagram)
        self.assertEqual((kept["rev"], kept["from_text"]["keys"]), (2, ["t-3", "t-4", "t-5"]))
        self.assertEqual([a["key"] for a in kept["annotations"]], ["t-3", "t-4", "t-5"])
        self.assertEqual(sorted(kept["from_text"]["drawn"]), ["t-3", "t-4", "t-5"])

    def test_a_persons_edit_is_not_drawn_over_unasked(self) -> None:
        diagram = self._made()
        self._by_hand(diagram, lambda data: data["annotations"][0].update(at=[500, 500]))
        self.assertTrue(agent_diagram.read_diagram(self.root, self.out, diagram)["edited"])
        before, page = self._bytes(diagram), _Page(self.out)
        for unasked in (False, "false", "yes"):
            with self.assertRaisesRegex(agent.AgentError, "not as you last drew them"):
                self._change(diagram, page, text="users { id }", replace_edited=unasked)
        self.assertEqual((self._bytes(diagram), page.calls), (before, []))
        got = self._change(diagram, page, text="users { id }", replace_edited=True)
        self.assertEqual(got["state"], "drawn")
        self.assertFalse(agent_diagram.read_diagram(self.root, self.out, diagram)["edited"])

    def test_a_shape_taken_off_is_an_edit_and_one_added_is_not(self) -> None:
        diagram = self._made()
        self._by_hand(diagram, lambda data: data["annotations"].append(
            {"key": "note-1", "role": "note", "label": "Ask finance", "at": [0, 300], "size": [200, 60]}))
        self.assertFalse(agent_diagram.read_diagram(self.root, self.out, diagram)["edited"])
        self._change(diagram, _Page(self.out), text="users { id }")
        self.assertIn("note-1", [a["key"] for a in self._file(diagram)["annotations"]])
        self._by_hand(diagram, lambda data: data["annotations"].pop())
        self.assertTrue(agent_diagram.read_diagram(self.root, self.out, diagram)["edited"])

    def test_a_persons_shape_in_a_frame_the_text_drew_is_an_edit(self) -> None:
        # Replacing the frame takes what sits in it, and no hash changes.
        diagram = self._made(frame=True)
        self._by_hand(diagram, lambda data: data["annotations"].append(
            {"key": "note-1", "role": "note", "label": "Mine", "in": ["t-1"], "at": [10, 30], "size": [90, 40]}))
        self.assertTrue(agent_diagram.read_diagram(self.root, self.out, diagram)["edited"])

    def test_the_lines_that_go_with_what_is_replaced_are_counted(self) -> None:
        diagram = self._made()
        self._by_hand(diagram, lambda data: data["annotations"].extend([
            {"key": "note-1", "role": "note", "label": "Mine", "at": [0, 300], "size": [90, 40]},
            {"key": "ln-9", "role": "line", "from": "note-1", "to": "t-1"}]))
        got = self._change(diagram, _Page(self.out, keys=["t-3", "t-4"]), text="users { id }")
        self.assertIn("1 of the lines and shapes the person drew went", got["said"])
        # The canvas may give a new line the key of the one that went.
        self._by_hand(diagram, lambda data: data["annotations"].append(
            {"key": "shape-9", "role": "line", "from": "note-1", "to": "t-3"}))
        got = self._change(diagram, _Page(self.out, keys=["t-5", "shape-9"]), text="users { id }")
        self.assertIn("1 of the lines and shapes the person drew went", got["said"])

    def test_a_change_that_is_not_drawn_leaves_the_file_as_it_was(self) -> None:
        diagram = self._made()
        before = self._bytes(diagram)
        refused = self._change(diagram, _Page(self.out, saves=False, reply={"error": "line 1: no name"}), text="{")
        self.assertEqual((refused["state"], refused["said"]), ("refused", "line 1: no name"))
        lost = self._change(diagram, _Page(self.out, saves=False, reply=dict(_LOST)), text="users { id }")
        self.assertEqual(lost["state"], "refused")
        self.assertIn("keeps its old text", lost["said"])

        def broken(draft_id, text, kind):
            raise OSError("no port")

        with self.assertRaises(OSError):
            self._change(diagram, broken, text="users { id }")
        self.assertEqual(self._bytes(diagram), before)

    def test_a_change_without_a_browser_keeps_the_new_text_waiting(self) -> None:
        diagram = self._made()
        got = self._change(diagram, text="carts { id }")
        self.assertEqual((got["state"], got["drawn"], got["text"]), ("drawn", False, "carts { id }"))
        self.assertNotIn("file", got)                   # not the old text's picture
        kept = self._file(diagram)
        self.assertEqual((kept["rev"], kept["from_text"]["pending"], kept["from_text"]["keys"]),
                         (2, True, ["t-1", "t-2"]))
        self.assertFalse(agent_diagram.read_diagram(self.root, self.out, diagram)["edited"])
        # A hand's change to what is still on the sheet is seen all the same.
        self._by_hand(diagram, lambda data: data["annotations"][0].update(at=[9, 9]))
        with self.assertRaises(agent.AgentError):
            self._change(diagram, text="carts { id }")

    def test_the_revision_is_the_old_one_until_the_drawing_is_there(self) -> None:
        # A canvas that loaded the new number with the old shapes would never
        # load again, and would save the old shapes over the new drawing.
        seen = []

        def watched(page):
            def drawer(draft_id, text, kind):
                seen.append(self._file(draft_id).get("rev"))
                got = page(draft_id, text, kind)
                seen.append(self._file(draft_id).get("rev"))
                return got

            return drawer

        diagram = self._draw(watched(_Page(self.out)))["diagram"]
        self.assertEqual((seen, self._file(diagram)["rev"]), ([None, None], 1))
        refusal = {"error": "line 1: no name"}
        for reply in (refusal, dict(_LOST)):
            del seen[:]
            got = self._change(diagram, watched(_Page(self.out, saves=False, reply=reply)), text="{")
            self.assertEqual((got["state"], seen, self._file(diagram)["rev"]), ("refused", [1, 1], 1))
        del seen[:]
        self._change(diagram, watched(_Page(self.out)), text="users { id }")
        self.assertEqual((seen, self._file(diagram)["rev"]), ([1, 1], 2))

    def test_a_title_change_waits_for_the_draw_in_progress(self) -> None:
        diagram, replies, waited = self._made(), [], []
        renaming = threading.Thread(target=lambda: replies.append(self._change(diagram, title="Renamed")))
        page = _Page(self.out, "carts", keys=["t-7"])

        def drawer(draft_id, text, kind):
            renaming.start()
            renaming.join(1.0)
            waited.append(renaming.is_alive())
            return page(draft_id, text, kind)

        self._change(diagram, drawer, text="carts { id }")
        renaming.join(60.0)
        self.assertEqual((waited, [r["title"] for r in replies]), ([True], ["Renamed"]))
        kept = self._file(diagram)
        self.assertEqual((kept["title"], [a["label"] for a in kept["annotations"]], kept["rev"]),
                         ("Renamed", ["carts"], 3))

    def test_a_redraw_that_lost_its_answer_is_known_by_the_missing_mark(self) -> None:
        # The same keys and a line that comes back as it was, which is what a
        # column added to a diagram with a relationship looks like.
        line = {"key": "ln-1", "role": "line", "from": "t-1", "to": "t-2"}

        def redraw(labels):
            page = _Page(self.out, *labels, reply=dict(_LOST))

            def drawer(draft_id, text, kind):
                got = page(draft_id, text, kind)
                self._by_hand(draft_id, lambda data: data["annotations"].append(dict(line)))
                data = self._file(draft_id)
                data["from_text"]["keys"] = ["t-1", "t-2", "ln-1"]
                agent_diagram._write(self.out, data)
                return got

            return drawer

        made = self._draw(redraw(("users", "orders")))
        self.assertTrue(made["drawn"])
        got = self._change(made["diagram"], redraw(("users", "carts")), text="carts { id }")
        self.assertEqual((got["state"], got["drawn"], got["text"]), ("drawn", True, "carts { id }"), got)
        kept = self._file(made["diagram"])
        self.assertEqual((kept["rev"], kept["from_text"]["text"]), (2, "carts { id }"))
        self.assertFalse(agent_diagram.read_diagram(self.root, self.out, made["diagram"])["edited"])

    def test_no_way_out_of_a_draw_leaves_the_waiting_mark(self) -> None:
        during = []

        def seen(page):
            def drawer(draft_id, text, kind):
                during.append(self._file(draft_id)["from_text"].get("waiting"))
                return page(draft_id, text, kind)

            return drawer

        def silent(reply):
            return _Page(self.out, saves=False, reply=reply)

        def nobody(draft_id, text, kind):
            return None

        def broken(draft_id, text, kind):
            raise OSError("no port")

        def mark(diagram):
            return self._file(diagram)["from_text"].get("waiting")

        ways = (_Page(self.out), nobody, silent(dict(_LOST)), silent({"keys": [], "kind": "er"}))
        for way in ways:
            self.assertIsNone(mark(self._draw(seen(way))["diagram"]))
        diagram = self._made()
        for way in ways + (silent({"error": "line 1: no name"}),):
            self._change(diagram, seen(way), text="users { id }")
            self.assertIsNone(mark(diagram))
        with self.assertRaises(OSError):
            self._change(diagram, seen(broken), text="users { id }")
        self.assertIsNone(mark(diagram))
        drafts = self._drafts()
        for way in (silent({"error": "no"}), broken):
            try:
                self._draw(seen(way))
            except OSError:
                pass
        self.assertEqual(self._drafts(), drafts)
        self.assertEqual(during, [True] * len(during))
        self.assertEqual(len(during), 2 * len(ways) + 4)

    def test_a_refused_change_to_an_unfinished_draw_leaves_it_marked(self) -> None:
        diagram = self._made()
        self._by_hand(diagram, lambda data: data["from_text"].update(waiting=True))
        before = self._bytes(diagram)
        for reply in ({"error": "line 1: no name"}, dict(_LOST)):
            got = self._change(diagram, _Page(self.out, saves=False, reply=reply), text="{")
            self.assertEqual(got["state"], "refused")
            self.assertIn("earlier draw of this diagram did not finish", got["said"])
            self.assertEqual(self._bytes(diagram), before)

    def test_a_draw_that_never_finished_is_read_as_not_drawn(self) -> None:
        # A server killed mid-draw leaves the mark.
        diagram = self._made()
        self._by_hand(diagram, lambda data: data["from_text"].update(waiting=True))
        got = agent_diagram.read_diagram(self.root, self.out, diagram)
        self.assertEqual((got["state"], got["drawn"]), ("drawn", False), got)
        self.assertNotIn("file", got)
        self.assertIn("did not finish", got["said"])
        self.assertEqual(agent_diagram.diagram_panel(self.root, self.out, diagram)["svg"], "")

    def test_a_persons_save_during_a_lost_draw_is_not_taken_for_the_drawing(self) -> None:
        def person(draft_id, text, kind):
            self._by_hand(draft_id, lambda data: data.setdefault("annotations", []).append(
                {"key": "note-1", "role": "note", "label": "Mine", "at": [0, 300], "size": [90, 40]}))
            return dict(_LOST)

        made = self._draw(person)
        self.assertEqual((made["drawn"], self._file(made["diagram"])["from_text"]["pending"]), (False, True))
        diagram = self._made()
        before = self._file(diagram)
        got = self._change(diagram, person, text="carts { id }")
        self.assertEqual(got["state"], "refused")
        self.assertIn("not drawn in 30 seconds", got["said"])
        kept = self._file(diagram)
        self.assertEqual((kept["from_text"], kept["rev"]), (before["from_text"], before["rev"]))
        self.assertIn("note-1", [a["key"] for a in kept["annotations"]])

    def test_a_picture_that_cannot_be_made_is_not_a_refusal(self) -> None:
        failed = mock.patch.object(agent_diagram, "_svg", side_effect=agent.AgentError("no painter"))
        with failed:
            made = self._draw(_Page(self.out))
            changed = self._change(made["diagram"], _Page(self.out), text="users { id }")
            renamed = self._change(made["diagram"], title="Renamed")
        for got in (made, changed, renamed):
            self.assertEqual((got["state"], got["drawn"]), ("drawn", True), got)
            self.assertNotIn("file", got)
            self.assertIn("no picture", got["said"])

    def test_a_diagram_of_a_text_alone_is_changed_by_its_text(self) -> None:
        diagram = self._made()
        before = self._bytes(diagram)
        for what in ({"add": ["SYS-GL"]}, {"remove": ["SYS-GL"]}, {"sketch": [{"label": "X"}]},
                     {"connect": [{"from": "t-1", "to": "t-2"}]}, {"remove_sketch": ["t-1"]},
                     {"text": "a { id }", "add": ["SYS-GL"]}, {}):
            with self.assertRaisesRegex(agent.AgentError, "text", msg=what):
                self._change(diagram, **what)
        with self.assertRaisesRegex(agent.AgentError, "propose_change"):
            agent_diagram.promote_sketch(self.root, self.out, diagram, "t-1")
        self.assertEqual(self._bytes(diagram), before)
        self.assertEqual(self._change(diagram, title="New name")["title"], "New name")
        self.assertEqual(self._file(diagram)["rev"], 2)

    def test_a_diagram_of_records_alone_takes_no_text(self) -> None:
        records = agent_diagram.make_diagram(self.root, self.out, "Ledgers", records=["SYS-GL"])["diagram"]
        before, page = self._bytes(records), _Page(self.out)
        for what in ({"text": "a { id }"}, {"replace_edited": True}):
            with self.assertRaisesRegex(agent.AgentError, "text", msg=what):
                self._change(records, page, **what)
        self.assertEqual((self._bytes(records), page.calls), (before, []))
        for absent in ("kind", "text", "drawn", "edited"):
            self.assertNotIn(absent, agent_diagram.read_diagram(self.root, self.out, records))

    def _records_with_a_persons_text(self, title: str) -> str:
        """A diagram of records a person then used From text on, as their
        save leaves it: the text and its keys, no hashes."""
        diagram = agent_diagram.make_diagram(self.root, self.out, title, records=["SYS-GL"])["diagram"]
        self._by_hand(diagram, lambda data: data.update(
            annotations=[{"key": "shape-1", "role": "shape", "label": "Till", "at": [0, 300], "size": [180, 64]},
                         {"key": "shape-2", "role": "shape", "label": "Bank", "at": [240, 300], "size": [180, 64]},
                         {"key": "line-1", "role": "line", "from": "shape-1", "to": "shape-2"}],
            from_text={"text": "Till > Bank", "kind": "flow", "keys": ["shape-1", "shape-2", "line-1"]}))
        return diagram

    def test_a_text_a_person_typed_takes_nothing_from_a_diagram_of_records(self) -> None:
        diagram = self._records_with_a_persons_text("Mixed")
        read = agent_diagram.read_diagram(self.root, self.out, diagram)
        self.assertEqual((read["records"], read["sketch"], read["lines"], read["text"], read["kind"],
                          read["drawn"], read["edited"]),
                         (["SYS-GL"], [], [], "Till > Bank", "flow", True, True))
        # Both are said, and neither for the other.
        self.assertIn("records of the catalog", read["said"])
        self.assertIn("drawn from its text", read["said"])
        self.assertNotIn("person put", read["said"])

        got = self._change(diagram, add=["SYS-CORE-LEDGER"])
        self.assertEqual((got["records"], got["text"], got["sketch"]),
                         (["SYS-GL", "SYS-CORE-LEDGER"], "Till > Bank", []))
        got = self._change(diagram, sketch=[{"label": "Ledger Sync", "key": "sync"}],
                           connect=[{"from": "sync", "to": "SYS-GL"}])
        self.assertEqual([box["key"] for box in got["sketch"]], ["sync"])
        self.assertEqual([(line["from"], line["to"]) for line in got["lines"]], [("sync", "SYS-GL")])
        self.assertIn("only drawing", got["said"])
        # The text's shapes are not sketch: they go by changing the text.
        with self.assertRaisesRegex(agent.AgentError, "text"):
            self._change(diagram, remove_sketch=["shape-1"])
        with self.assertRaisesRegex(agent.AgentError, "propose_change"):
            agent_diagram.promote_sketch(self.root, self.out, diagram, "shape-1")
        ready = agent_diagram.promote_sketch(self.root, self.out, diagram, "sync", owner="Finance",
                                             requester="Sam")
        self.assertIn(ready["state"], ("ready", "needs_decision", "refused"), ready)
        got = self._change(diagram, remove_sketch=["sync"], remove=["SYS-CORE-LEDGER"])
        self.assertEqual((got["records"], got["sketch"], got["lines"]), (["SYS-GL"], [], []))
        self.assertEqual(self._file(diagram)["from_text"]["text"], "Till > Bank")

        page = _Page(self.out)
        with self.assertRaisesRegex(agent.AgentError, "not as you last drew them"):
            self._change(diagram, page, text="users { id }")
        self.assertEqual(page.calls, [])
        got = self._change(diagram, page, text="users { id }", replace_edited=True)
        self.assertEqual((got["state"], got["text"], got["records"], got["edited"]),
                         ("drawn", "users { id }", ["SYS-GL"], False), got)

    def test_a_picture_of_a_text_alone_does_not_say_it_is_the_model(self) -> None:
        alone = self._made()
        both = self._records_with_a_persons_text("Of both")
        said = {}
        for diagram in (alone, both):
            file = agent_diagram.read_diagram(self.root, self.out, diagram)["file"]
            said[diagram] = Path(file).read_text(encoding="utf-8")
        self.assertIn("nothing from the model", said[alone])
        self.assertNotIn("Generated from the model", said[alone])
        self.assertIn("Generated from the model", said[both])
        # A lane that stands for an actor is a record, with no box of its own.
        self._by_hand(alone, lambda data: data["annotations"].extend([
            {"key": "pool-1", "role": "pool", "label": "Refund", "at": [0, 400], "size": [400, 120]},
            {"key": "lane-1", "role": "lane", "label": "Teller", "in": ["pool-1"], "at": [0, 30], "size": [400, 90],
             "stands_for": "SYS-GL"}]))
        file = agent_diagram.read_diagram(self.root, self.out, alone)["file"]
        self.assertIn("Generated from the model", Path(file).read_text(encoding="utf-8"))

    def test_what_stands_for_a_record_is_said_to_be_in_the_catalog(self) -> None:
        # The foot of the picture counted it, and the reply beside the
        # picture said nothing on it was in the catalog.
        diagram = self._made()
        said = agent_diagram.read_diagram(self.root, self.out, diagram)["said"]
        self.assertIn("nothing on it is in the catalog", said)
        self._by_hand(diagram, lambda data: data["annotations"].append(
            {"key": "box-1", "role": "shape", "label": "Ledger", "at": [0, 400], "size": [180, 64],
             "stands_for": "SYS-GL"}))
        said = agent_diagram.read_diagram(self.root, self.out, diagram)["said"]
        self.assertNotIn("nothing on it is in the catalog", said)
        self.assertIn("1 of its shapes and lanes stands for a record of the catalog", said)

    def test_a_draft_is_never_seen_half_written(self) -> None:
        # Written in place, the file was empty for a moment, and a canvas
        # saving in that moment found nothing in it to keep.
        diagram, seen = self._made(), []
        path = self.out / "diagrams" / ("%s.view.yaml" % diagram)
        replace = os.replace

        def looks(made, target):
            seen.append((Path(target), bool(self._file(diagram)["from_text"]["text"])))
            return replace(made, target)

        with mock.patch("terrane.loader.os.replace", looks):
            self._change(diagram, title="Named again")
        self.assertEqual(seen, [(path, True)])
        self.assertEqual(self._file(diagram)["title"], "Named again")
        self.assertEqual([p.name for p in path.parent.iterdir() if p.name.endswith(".new")], [])

    def test_the_last_record_stays_on_a_diagram_that_has_a_text(self) -> None:
        # Off, the diagram was of its text alone, and a sketch box on it could
        # be neither changed nor taken off.
        diagram = self._records_with_a_persons_text("Last record")
        self._change(diagram, sketch=[{"label": "Ledger Sync", "key": "sync"}])
        before = self._bytes(diagram)
        with self.assertRaisesRegex(agent.AgentError, "add and remove in one call"):
            self._change(diagram, remove=["SYS-GL"])
        self.assertEqual(self._bytes(diagram), before)
        got = self._change(diagram, remove=["SYS-GL"], add=["SYS-CORE-LEDGER"])
        self.assertEqual((got["records"], [b["key"] for b in got["sketch"]]), (["SYS-CORE-LEDGER"], ["sync"]))
        self.assertEqual(self._change(diagram, remove_sketch=["sync"])["sketch"], [])

    def test_shapes_with_no_record_of_what_was_drawn_are_asked_about(self) -> None:
        diagram = self._made()
        self.assertFalse(agent_diagram.read_diagram(self.root, self.out, diagram)["edited"])
        # As a person's save leaves it: the text and its keys, no hashes.
        self._by_hand(diagram, lambda data: data["from_text"].pop("drawn"))
        self.assertTrue(agent_diagram.read_diagram(self.root, self.out, diagram)["edited"])
        before, page = self._bytes(diagram), _Page(self.out)
        with self.assertRaisesRegex(agent.AgentError, "not as you last drew them"):
            self._change(diagram, page, text="users { id }")
        self.assertEqual((self._bytes(diagram), page.calls), (before, []))
        got = self._change(diagram, page, text="users { id }", replace_edited=True)
        self.assertEqual(got["state"], "drawn", got)
        self.assertFalse(agent_diagram.read_diagram(self.root, self.out, diagram)["edited"])

    def test_a_waiting_text_a_persons_browser_drew_is_asked_about(self) -> None:
        diagram = agent_diagram.draw_diagram(self.root, self.out, "Orders", "users { id }", "er")["diagram"]
        self.assertFalse(agent_diagram.read_diagram(self.root, self.out, diagram)["edited"])

        def drawn_in_the_browser(data: dict) -> None:
            data["annotations"] = [{"key": "t-1", "role": "note", "label": "users", "at": [0, 0], "size": [200, 60]}]
            data["from_text"] = {"text": "users { id }", "kind": "er", "keys": ["t-1"]}

        self._by_hand(diagram, drawn_in_the_browser)
        self.assertTrue(agent_diagram.read_diagram(self.root, self.out, diagram)["edited"])

    def test_a_record_a_person_puts_on_it_is_not_said_to_be_drawing(self) -> None:
        diagram = self._made()
        self._by_hand(diagram, lambda data: data.update(scope={"pin": ["SYS-GL"]}))
        got = agent_diagram.read_diagram(self.root, self.out, diagram)
        self.assertEqual(got["records"], ["SYS-GL"])
        self.assertIn("records of the catalog", got["said"])
        self.assertNotIn("nothing on it is in the catalog", got["said"])
        # A record dropped on it, it still takes new text.
        got = self._change(diagram, _Page(self.out), text="users { id }")
        self.assertEqual((got["state"], got["drawn"], got["records"]), ("drawn", True, ["SYS-GL"]), got)

    def test_what_is_not_a_text_or_a_kind_is_refused_before_anything_is_opened(self) -> None:
        page = _Page(self.out)
        for title, text, kind in (("Orders", "a" * 20001, "er"), ("Orders", "  \n ", "er"), ("Orders", None, ""),
                                  ("Orders", "a > b", "estate"), ("Orders", "a > b", "gantt"), ("", "a > b", "")):
            with self.assertRaises(agent.AgentError, msg=(title, kind)):
                self._draw(page, title, text, kind)
        diagram = self._made()
        with self.assertRaisesRegex(agent.AgentError, "20000"):
            self._change(diagram, page, text="a" * 20001)
        self.assertEqual(page.calls, [])
        self.assertEqual(len(self._drafts()), 1)

    def test_the_door_hands_the_drawer_to_the_two_tools_that_draw(self) -> None:
        page = _Page(self.out)
        made = agent.call(self.root, self.out, "draw_diagram", {"title": "Orders", "text": "users { id }"},
                          drawer=page)
        self.assertEqual((made["state"], made["drawn"]), ("drawn", True), made)
        changed = agent.call(self.root, self.out, "change_diagram",
                             {"diagram": made["diagram"], "text": "users { id }", "replace_edited": False},
                             drawer=page)
        self.assertEqual((changed["state"], len(page.calls)), ("drawn", 2), changed)
        read = agent.call(self.root, self.out, "read_diagram", {"diagram": made["diagram"]}, drawer=page)
        self.assertEqual(read["state"], "drawn", read)
        # The drawer is the server's to give, never a caller's argument.
        for tool, arguments in (("draw_diagram", {"title": "Orders"}),
                                ("draw_diagram", {"title": "O", "text": "a > b", "drawer": "x"})):
            self.assertEqual(agent.call(self.root, self.out, tool, arguments)["state"], "refused")


if __name__ == "__main__":
    unittest.main()
