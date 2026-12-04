"""A draft diagram on the app's canvas: one an agent made, kept outside
the estate, opened and changed there as the estate's own are, and kept in
the estate only when a person says so."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from _fixture import REPO, Sandbox, remove_scratch

from terrane import agent, agent_diagram
from terrane.loader import read_data_file


def _server(root: Path, drafts):
    sys.path.insert(0, str(REPO / "80_APP" / "app"))
    import importlib

    import server as server_module

    importlib.reload(server_module)
    server_module.REPO_ROOT = root
    server_module.DRAFTS = drafts
    return server_module


class TestADraftOnTheCanvas(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sandbox = Sandbox(seed=True)
        cls.root = cls.sandbox.__enter__()
        cls.addClassCleanup(cls.sandbox.__exit__, None, None, None)
        cls.out = Path(tempfile.mkdtemp(prefix="aac-draft-"))
        cls.addClassCleanup(remove_scratch, cls.out, "aac-draft-")
        cls.server = _server(cls.root, cls.out / "diagrams")

    def _views(self) -> list:
        return sorted(p.name for p in (self.root / "30_VIEWS").iterdir())

    def _make(self, title: str) -> str:
        return agent_diagram.make_diagram(self.root, self.out, title, records=["SYS-GL", "SYS-CORE-LEDGER"])["diagram"]

    def test_the_canvas_opens_it_and_saves_it_where_it_is(self) -> None:
        diagram, before = self._make("Ledgers"), self._views()
        opened = self.server.api_view({"id": [diagram]}, {})
        self.assertTrue(opened["draft"])
        self.assertEqual(opened["data"]["scope"]["pin"], ["SYS-GL", "SYS-CORE-LEDGER"])
        # What the canvas sends as a person draws: a note of their own, a box moved.
        data = dict(opened["data"], annotations=[{"key": "note-1", "role": "note", "label": "Ask finance",
                                                  "at": [20, 300], "size": [200, 60]}],
                    positions={"SYS-GL": [420, 60]})
        saved = self.server.api_canvas_save({}, {"id": diagram, "data": data})
        self.assertTrue(saved["draft"])
        self.assertEqual(saved["id"], diagram)
        self.assertEqual(self._views(), before)                 # not a file of the estate's
        kept = read_data_file(self.out / "diagrams" / ("%s.view.yaml" % diagram))
        self.assertEqual(kept["positions"], {"SYS-GL": [420, 60]})
        # And the agent, asked next, sees what the person did.
        read = agent_diagram.read_diagram(self.root, self.out, diagram)
        self.assertEqual([box["label"] for box in read["sketch"]], ["Ask finance"])

    def test_a_draft_that_would_not_draw_is_not_saved(self) -> None:
        diagram = self._make("Unbroken")
        opened = self.server.api_view({"id": [diagram]}, {})
        with self.assertRaises(self.server.ApiError):
            self.server.api_canvas_save({}, {"id": diagram, "data": dict(opened["data"],
                                                                         places=[{"view": "no-such-view"}])})
        self.assertNotIn("places", read_data_file(self.out / "diagrams" / ("%s.view.yaml" % diagram)))

    def test_kept_it_is_the_estates_and_a_draft_no_longer(self) -> None:
        diagram, before = self._make("Ledgers to keep"), self._views()
        kept = self.server.api_canvas_keep({}, {"id": diagram})
        self.assertEqual(kept["id"], "ledgers-to-keep")
        self.assertEqual(sorted(set(self._views()) - set(before)), ["ledgers-to-keep.view.yaml"])
        data = read_data_file(self.root / "30_VIEWS" / "ledgers-to-keep.view.yaml")
        self.assertEqual(data["view_id"], "ledgers-to-keep")
        self.assertEqual(data["scope"]["pin"], ["SYS-GL", "SYS-CORE-LEDGER"])
        self.assertIn("ledgers-to-keep", [v["viewId"] for v in self.server.api_overview({}, {})["views"]])
        self.assertFalse((self.out / "diagrams" / ("%s.view.yaml" % diagram)).exists())
        with self.assertRaises(agent.AgentError):
            agent_diagram.read_diagram(self.root, self.out, diagram)
        with self.assertRaises(self.server.ApiError):
            self.server.api_canvas_keep({}, {"id": diagram})

    def test_the_canvas_can_be_framed_without_its_surroundings(self) -> None:
        # In a chat's panel the canvas is all there is room for: asked for
        # with `?embed=1`, it drops the sidebar and says to the page that
        # frames it when it is up and when it has saved.
        web = REPO / "80_APP" / "web"
        app = (web / "app.js").read_text(encoding="utf-8")
        canvas = (web / "canvas" / "canvas.js").read_text(encoding="utf-8")
        styles = (web / "styles.css").read_text(encoding="utf-8")
        self.assertIn("embed=1", app)
        self.assertIn(".embedded .rail", styles)
        for said in ('"ready"', '"saved"', '"kept"'):
            self.assertIn("tellFrame(" + said, canvas)
        # And nothing in what the server sends forbids being framed.
        self.assertNotIn("frame-ancestors", (REPO / "80_APP" / "app" / "server.py").read_text(encoding="utf-8"))
        self.assertNotIn("X-Frame-Options", (REPO / "80_APP" / "app" / "server.py").read_text(encoding="utf-8"))

    def test_only_a_draft_of_this_servers_is_opened_as_one(self) -> None:
        for view_id in ("draft-nothing-000000", "../x", "draft-..%2f"):
            with self.assertRaises(self.server.ApiError):
                self.server.api_view({"id": [view_id]}, {})
        diagram = self._make("Nowhere")
        self.server.DRAFTS = None
        try:
            with self.assertRaises(self.server.ApiError):
                self.server.api_view({"id": [diagram]}, {})
        finally:
            self.server.DRAFTS = self.out / "diagrams"


if __name__ == "__main__":
    unittest.main()
