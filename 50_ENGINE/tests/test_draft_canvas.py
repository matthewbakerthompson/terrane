"""A draft diagram on the app's canvas: one an agent made, kept outside
the estate, opened and changed there as the estate's own are, and kept in
the estate only when a person says so."""

from __future__ import annotations

import os
import sys
import tempfile
import time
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

    def _text_draft(self, title: str, **from_text) -> str:
        """A draft that holds the text it was drawn from and a revision of 4,
        written as an assistant's write would leave it."""
        from terrane.sketch import yaml_text

        diagram = self._make(title)
        path = self.out / "diagrams" / ("%s.view.yaml" % diagram)
        data = read_data_file(path)
        data["from_text"] = dict({"text": "A > B", "kind": "flow", "keys": ["t-1", "t-2"],
                                  "drawn": {"t-1": "ab12", "t-2": "cd34"}}, **from_text)
        data["rev"] = 4
        path.write_text(yaml_text(data), encoding="utf-8")
        return diagram

    def _file(self, diagram: str) -> dict:
        return read_data_file(self.out / "diagrams" / ("%s.view.yaml" % diagram))

    def test_a_persons_save_keeps_the_text_and_the_revision(self) -> None:
        diagram = self._text_draft("Kept text")
        data = {k: v for k, v in self.server.api_view({"id": [diagram]}, {})["data"].items()
                if k not in ("from_text", "rev")}
        self.server.api_canvas_save({}, {"id": diagram, "data": dict(data, positions={"SYS-GL": [10, 20]})})
        saved = self._file(diagram)
        self.assertEqual(saved["rev"], 4)
        self.assertEqual(saved["from_text"]["text"], "A > B")
        self.assertEqual(saved["positions"], {"SYS-GL": [10, 20]})
        # A rev in the body does not move the file's, and a null text removes it.
        self.server.api_canvas_save({}, {"id": diagram, "data": dict(data, rev=99, from_text=None)})
        saved = self._file(diagram)
        self.assertEqual(saved["rev"], 4)
        self.assertNotIn("from_text", saved)

    def test_a_save_from_before_the_assistants_write_is_held(self) -> None:
        diagram = self._text_draft("Held")
        path = self.out / "diagrams" / ("%s.view.yaml" % diagram)
        data = {k: v for k, v in self.server.api_view({"id": [diagram]}, {})["data"].items()
                if k not in ("from_text", "rev")}
        moved = dict(data, positions={"SYS-GL": [10, 20]})
        before = path.read_bytes()
        answer = self.server.api_canvas_save({}, {"id": diagram, "data": moved, "rev": 3})
        self.assertEqual(answer, {"held": True, "rev": 4, "drawing": False})
        self.assertEqual(path.read_bytes(), before)
        # Loaded since the write, or from a page that does not say: saved.
        for body, spot in ((dict(rev=4), [30, 40]), ({}, [50, 60])):
            self.server.api_canvas_save({}, dict(body, id=diagram, data=dict(data, positions={"SYS-GL": spot})))
            self.assertEqual(self._file(diagram)["positions"], {"SYS-GL": spot})
            self.assertEqual(self._file(diagram)["rev"], 4)

    def test_a_diagram_of_the_estate_is_saved_whatever_revision_the_page_says(self) -> None:
        from terrane.sketch import yaml_text

        diagram = self._make("Kept and saved")
        self.server.api_canvas_keep({}, {"id": diagram})
        kept = self.server.api_view({"id": [sorted(p for p in self._views() if "kept-and-saved" in p)[0]
                                            .split(".")[0]]}, {})["data"]
        path = self.root / "30_VIEWS" / ("%s.view.yaml" % kept["view_id"])
        path.write_text(yaml_text(dict(kept, rev=4)), encoding="utf-8")
        answer = self.server.api_canvas_save({}, {"id": kept["view_id"], "rev": 0,
                                                  "data": dict(kept, positions={"SYS-GL": [70, 80]})})
        self.assertNotIn("held", answer)
        self.assertEqual(read_data_file(path)["positions"], {"SYS-GL": [70, 80]})

    def test_the_drawn_hashes_stand_while_the_boxes_are_the_same(self) -> None:
        diagram = self._text_draft("Kept hashes")
        data = {k: v for k, v in self.server.api_view({"id": [diagram]}, {})["data"].items()
                if k not in ("from_text", "rev")}
        # The canvas read the text again and sent it without the hashes: the
        # same boxes, so the file's hashes of what was drawn stand.
        same = {"text": "A > B > C", "kind": "flow", "keys": ["t-1", "t-2"]}
        self.server.api_canvas_save({}, {"id": diagram, "data": dict(data, from_text=same)})
        saved = self._file(diagram)["from_text"]
        self.assertEqual(saved["text"], "A > B > C")
        self.assertEqual(saved["drawn"], {"t-1": "ab12", "t-2": "cd34"})
        # Other boxes: the old hashes would name boxes that are gone, so they go.
        other = {"text": "A > B > C", "kind": "flow", "keys": ["t-1", "t-3"]}
        self.server.api_canvas_save({}, {"id": diagram, "data": dict(data, from_text=other)})
        self.assertNotIn("drawn", self._file(diagram)["from_text"])
        # A body that brings its own hashes keeps those.
        own = dict(other, drawn={"t-1": "ee55"})
        self.server.api_canvas_save({}, {"id": diagram, "data": dict(data, from_text=own)})
        self.assertEqual(self._file(diagram)["from_text"]["drawn"], {"t-1": "ee55"})

    def test_hashes_of_a_text_still_waiting_to_be_drawn_are_not_kept(self) -> None:
        # The new boxes may take the old keys, and the old hashes would then
        # say a person had changed every one of them.
        diagram = self._text_draft("Waiting text", pending=True)
        data = {k: v for k, v in self.server.api_view({"id": [diagram]}, {})["data"].items()
                if k not in ("from_text", "rev")}
        drawn = {"text": "A > B", "kind": "flow", "keys": ["t-1", "t-2"]}
        self.server.api_canvas_save({}, {"id": diagram, "data": dict(data, from_text=drawn)})
        self.assertEqual(self._file(diagram)["from_text"], drawn)

    def _saved_over_a_draw_in_flight(self, title: str, **body) -> dict:
        """The `from_text` left by a save made while a draw is marked as
        waiting: the mark is how the assistant's tool tells the page's save
        from a person's."""
        diagram = self._text_draft(title, waiting=True)
        data = {k: v for k, v in self.server.api_view({"id": [diagram]}, {})["data"].items()
                if k not in ("from_text", "rev")}
        self.server.api_canvas_save({}, {"id": diagram, "data": dict(data, **body)})
        return self._file(diagram)["from_text"]

    def test_a_save_that_brings_the_text_takes_off_the_waiting_mark(self) -> None:
        drawn = {"text": "A > B", "kind": "flow", "keys": ["t-1", "t-2"]}
        self.assertNotIn("waiting", self._saved_over_a_draw_in_flight("Page saves", from_text=drawn))

    # ---- a person and a draw at the same time ----

    def _body(self, diagram: str, **more) -> dict:
        """What the canvas sends for a person who loaded the draft as it is."""
        opened = self.server.api_view({"id": [diagram]}, {})["data"]
        data = {k: v for k, v in opened.items() if k not in ("from_text", "rev")}
        return {"id": diagram, "rev": opened.get("rev") or 0, "data": dict(data, **more)}

    def _note(self, key: str = "note-1") -> dict:
        return {"key": key, "role": "note", "label": "Ask finance", "at": [20, 300], "size": [200, 60]}

    def _page_draws(self, diagram: str, text: str, label: str) -> dict:
        """The headless page's own save: the shapes it drew in place of the
        old ones, and the text they came from."""
        body = self._body(diagram)
        kept = self._file(diagram)["from_text"]
        body["data"]["annotations"] = [a for a in body["data"].get("annotations") or []
                                       if a["key"] not in kept["keys"]]
        body["data"]["annotations"].append({"key": "t-1", "role": "shape", "label": label, "at": [0, 0],
                                            "size": [180, 64]})
        body["data"]["from_text"] = {"text": text, "kind": "flow", "keys": ["t-1"]}
        return self.server.api_canvas_save({}, body)

    def _drawn(self, title: str) -> str:
        """A draft drawn from the text "Old", through the server."""
        def drawer(draft_id, text, kind):
            self.assertNotIn("held", self._page_draws(draft_id, text, "Old"))
            return {"keys": ["t-1"], "kind": "flow", "reads": ""}

        return agent_diagram.draw_diagram(self.root, self.out, title, "Old", "flow", drawer=drawer)["diagram"]

    def _redrawn(self, diagram: str, before=None, after=None) -> dict:
        def drawer(draft_id, text, kind):
            if before:
                before()
            self.assertNotIn("held", self._page_draws(draft_id, text, "New"))
            if after:
                after()
            return {"keys": ["t-1"], "kind": "flow", "reads": ""}

        return agent_diagram.change_diagram(self.root, self.out, diagram, text="New", drawer=drawer)

    def _aged(self, diagram: str) -> None:
        """The file as a server killed in the middle of a draw left it."""
        from terrane import draw_text

        path = self.out / "diagrams" / ("%s.view.yaml" % diagram)
        long_ago = time.time() - draw_text.LONGEST - 5
        os.utime(path, (long_ago, long_ago))

    def _asked_and_answered(self, diagram: str, when: str) -> None:
        body, answers = self._body(diagram, annotations=[
            {"key": "t-1", "role": "shape", "label": "Old", "at": [500, 500], "size": [180, 64]}, self._note()]), []

        def person():
            answers.append(self.server.api_canvas_save({}, body))
            answers.append(self.server.api_canvas_rev({"id": [diagram]}, {}))

        got = self._redrawn(diagram, **{when: person})
        self.assertTrue(got["drawn"])
        self.assertEqual(answers, [{"held": True, "rev": 1, "drawing": True},
                                   {"id": diagram, "rev": 1, "drawing": True}])
        # The assistant's drawing is what the file has, whole.
        now = self._file(diagram)
        self.assertEqual([(a["label"], a["at"]) for a in now["annotations"]], [("New", [0, 0])])
        self.assertEqual((now["rev"], now["from_text"]["text"]), (2, "New"))
        self.assertFalse(got["edited"])
        # The page's next look sees the write, and Keep mine saves the sheet
        # over it: the text it was drawn from with it, and the assistant is
        # told a person has been at it.
        self.assertEqual(self.server.api_canvas_rev({"id": [diagram]}, {}),
                         {"id": diagram, "rev": 2, "drawing": False})
        self.assertEqual(self.server.api_canvas_save({}, body), {"held": True, "rev": 2, "drawing": False})
        mine = dict(body, rev=2, data=dict(body["data"], from_text={"text": "Old", "kind": "flow", "keys": ["t-1"]}))
        self.assertNotIn("held", self.server.api_canvas_save({}, mine))
        self.assertEqual(len(self._file(diagram)["annotations"]), 2)
        self.assertTrue(agent_diagram.read_diagram(self.root, self.out, diagram)["edited"])

    def test_a_persons_save_before_the_page_has_drawn_is_held(self) -> None:
        # Written, the page's own save went over it, and the reply said
        # nothing of it.
        self._asked_and_answered(self._drawn("Before the page"), "before")

    def test_a_persons_save_after_the_page_has_drawn_is_held(self) -> None:
        # The page's save takes the mark off and the revision rises only
        # after it: a sheet saved between the two put the old shapes back
        # under the new text, and the reply said it was drawn.
        self._asked_and_answered(self._drawn("After the page"), "after")

    def test_a_persons_own_text_is_not_taken_for_the_page(self) -> None:
        # From text pressed while the assistant draws carries a text too.
        diagram, answers = self._drawn("Their own text"), []
        body = self._body(diagram, from_text={"text": "Mine", "kind": "flow", "keys": ["t-1"]})
        self._redrawn(diagram, before=lambda: answers.append(self.server.api_canvas_save({}, body)))
        self.assertTrue(answers[0].get("held"), answers)
        self.assertEqual(self._file(diagram)["from_text"]["text"], "New")

    def test_a_save_after_a_draw_that_was_refused_goes_through(self) -> None:
        # The revision does not rise, so the page asks whether the draw is
        # over and sends its save again.
        diagram, answers = self._drawn("Refused"), []
        body = self._body(diagram, annotations=[self._note()])

        def refuses(draft_id, text, kind):
            answers.append(self.server.api_canvas_save({}, body))
            return {"error": "line 1: no name"}

        got = agent_diagram.change_diagram(self.root, self.out, diagram, text="New", drawer=refuses)
        self.assertEqual((got["state"], answers[0].get("held")), ("refused", True))
        self.assertIs(self.server.api_canvas_rev({"id": [diagram]}, {})["drawing"], False)
        self.assertNotIn("held", self.server.api_canvas_save({}, body))
        self.assertEqual([a["key"] for a in self._file(diagram)["annotations"]], ["note-1"])

    def test_a_draft_being_drawn_is_not_kept(self) -> None:
        diagram, views, said = self._drawn("Kept mid draw"), self._views(), []

        def keeps():
            with self.assertRaises(self.server.ApiError) as caught:
                self.server.api_canvas_keep({}, {"id": diagram})
            said.append((caught.exception.status, caught.exception.message))

        got = self._redrawn(diagram, before=keeps, after=keeps)
        self.assertEqual(said, [(409, "The assistant is drawing this diagram. Try again in a moment.")] * 2)
        self.assertTrue(got["drawn"])
        self.assertEqual(self._views(), views)
        self.server.api_canvas_keep({}, {"id": diagram})
        self.assertEqual(len(self._views()), len(views) + 1)

    def test_a_mark_a_killed_server_left_does_not_lock_the_draft(self) -> None:
        diagram = self._text_draft("Killed", waiting=True)
        body = self._body(diagram, positions={"SYS-GL": [1, 2]})
        self.assertTrue(self.server.api_canvas_save({}, body).get("held"))
        self._aged(diagram)
        self.assertIs(self.server.api_canvas_rev({"id": [diagram]}, {})["drawing"], False)
        # Twice: the first save must not make the mark look new.
        for spot in ([1, 2], [3, 4]):
            body["data"]["positions"] = {"SYS-GL": spot}
            self.assertNotIn("held", self.server.api_canvas_save({}, body))
            self.assertEqual(self._file(diagram)["positions"], {"SYS-GL": spot})
        # Still said to be unfinished, until its text is drawn.
        self.assertIs(self._file(diagram)["from_text"]["waiting"], True)
        # With something on it, it can be kept, and the mark is not.
        kept = self.server.api_canvas_keep({}, {"id": diagram})
        self.assertNotIn("waiting", kept["data"]["from_text"])
        self.assertEqual(kept["errors"], [])

    def test_drawing_a_killed_draw_oneself_does_not_lock_the_draft(self) -> None:
        # From text opens on the file's own text, and drawn by a person after
        # the draw was killed it was taken for the assistant's page: their
        # next edits were held for a minute, with nothing drawing.
        diagram = self._text_draft("Killed, drawn by hand", waiting=True)
        self._aged(diagram)
        self.assertNotIn("held", self._page_draws(diagram, "A > B", "Mine"))
        self.assertIs(self.server.api_canvas_rev({"id": [diagram]}, {})["drawing"], False)
        body = self._body(diagram)
        body["data"]["annotations"].append(self._note())
        self.assertNotIn("held", self.server.api_canvas_save({}, body))
        self.assertEqual(self.server.api_canvas_keep({}, {"id": diagram})["errors"], [])

    def test_a_draw_begun_while_a_draft_is_kept_does_not_lose_it(self) -> None:
        from unittest import mock

        diagram = self._drawn("Kept as a draw begins")
        path = self.out / "diagrams" / ("%s.view.yaml" % diagram)
        real = self.server.api_canvas_save

        def marked_meanwhile(query, body):
            kept = real(query, body)
            data = self._file(diagram)
            data["from_text"] = {"text": "New", "kind": "flow", "keys": ["t-1"], "waiting": True}
            agent_diagram._write(self.out, data)
            return kept

        with mock.patch.object(self.server, "api_canvas_save", marked_meanwhile):
            kept = self.server.api_canvas_keep({}, {"id": diagram})
        self.assertIs(kept["draftLeft"], True)
        self.assertEqual(self._file(diagram)["from_text"]["text"], "New")
        self.assertTrue(path.exists())
        # What was kept is the diagram as it was when they pressed.
        self.assertEqual(kept["data"]["from_text"]["text"], "Old")
        self.assertIs(self.server.api_canvas_keep({}, {"id": self._drawn("Kept alone")})["draftLeft"], False)

    def test_a_refused_change_does_not_make_an_old_mark_new(self) -> None:
        diagram = self._text_draft("Killed then refused", waiting=True)
        self._aged(diagram)
        agent_diagram.change_diagram(self.root, self.out, diagram, text="New", replace_edited=True,
                                     drawer=lambda *_: {"error": "line 1: no name"})
        self.assertIs(self._file(diagram)["from_text"]["waiting"], True)
        self.assertIs(self.server.api_canvas_rev({"id": [diagram]}, {})["drawing"], False)

    def test_a_draft_not_drawn_yet_is_not_kept(self) -> None:
        # Kept, it was a view with nothing on it, which `terrane validate`
        # calls an error.
        views = self._views()
        waits = agent_diagram.draw_diagram(self.root, self.out, "Not drawn", "A > B", "flow")["diagram"]
        killed = agent_diagram.draw_diagram(self.root, self.out, "Not finished", "A > B", "flow")["diagram"]
        path = self.out / "diagrams" / ("%s.view.yaml" % killed)
        path.write_text(path.read_text(encoding="utf-8").replace("pending:", "waiting:"), encoding="utf-8")
        self.assertIs(self._file(killed)["from_text"]["waiting"], True)
        self._aged(killed)
        for diagram, words in ((waits, "has not been drawn yet"), (killed, "did not finish")):
            with self.assertRaises(self.server.ApiError) as caught:
                self.server.api_canvas_keep({}, {"id": diagram})
            self.assertEqual(caught.exception.status, 409)
            self.assertIn(words, caught.exception.message)
            self.assertTrue(self._file(diagram))
        self.assertEqual(self._views(), views)

    def test_a_save_over_an_empty_file_is_refused(self) -> None:
        # A file being written is empty for a moment, and one read then had
        # no text and no revision to keep: the save dropped both.
        diagram = self._text_draft("Half written")
        path = self.out / "diagrams" / ("%s.view.yaml" % diagram)
        body = self._body(diagram)
        path.write_bytes(b"")
        for call in (self.server.api_canvas_save, self.server.api_canvas_keep):
            with self.assertRaises(self.server.ApiError) as caught:
                call({}, body)
            self.assertEqual(caught.exception.status, 409)
        self.assertEqual(path.read_bytes(), b"")

    def test_a_save_over_a_file_that_will_not_read_is_refused(self) -> None:
        diagram = self._text_draft("Unreadable")
        path = self.out / "diagrams" / ("%s.view.yaml" % diagram)
        data = {k: v for k, v in self.server.api_view({"id": [diagram]}, {})["data"].items()
                if k not in ("from_text", "rev")}
        path.write_bytes(b"- just\n- a list\n")
        before = path.read_bytes()
        with self.assertRaises(self.server.ApiError) as caught:
            self.server.api_canvas_save({}, {"id": diagram, "data": data})
        self.assertIn("nothing was saved", caught.exception.message)
        self.assertEqual(path.read_bytes(), before)

    def test_the_revision_is_asked_for_by_id(self) -> None:
        diagram = self._text_draft("Asked rev")
        self.assertEqual(self.server.api_canvas_rev({"id": [diagram]}, {}),
                         {"id": diagram, "rev": 4, "drawing": False})
        plain = self._make("No rev yet")
        self.assertEqual(self.server.api_canvas_rev({"id": [plain]}, {})["rev"], 0)
        for bad in ("application-landscape", "draft-nothing-000000", "../x", ""):
            with self.assertRaises(self.server.ApiError, msg=bad) as caught:
                self.server.api_canvas_rev({"id": [bad]}, {})
            self.assertEqual(caught.exception.status, 404)

    def test_a_draft_that_will_not_read_is_no_draft_to_follow(self) -> None:
        diagram = self._text_draft("Broken rev")
        path = self.out / "diagrams" / ("%s.view.yaml" % diagram)
        path.write_bytes(b"title: [open\n")
        with self.assertRaises(self.server.ApiError) as caught:
            self.server.api_canvas_rev({"id": [diagram]}, {})
        self.assertEqual(caught.exception.status, 404)

    def test_a_draft_read_as_it_is_written_is_read_again(self) -> None:
        # A page told there is no draft stops asking, so one look that met a
        # half written file must not end it.
        from unittest import mock

        diagram, looks = self._text_draft("Being written"), []

        def reads(path):
            looks.append(path)
            if len(looks) == 1:
                raise ValueError("half written")
            return read_data_file(path)

        with mock.patch.object(self.server, "read_data_file", reads):
            self.assertEqual(self.server.api_canvas_rev({"id": [diagram]}, {})["rev"], 4)
        self.assertEqual(len(looks), 2)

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
        # And nothing in what the server sends forbids being framed, but for
        # a pinned app, which `terrane mcp` never starts; the header itself
        # is read both ways in test_app_served.
        source = (REPO / "80_APP" / "app" / "server.py").read_text(encoding="utf-8")
        self.assertFalse(self.server.PINNED)
        self.assertEqual(source.count("frame-ancestors"), 1)
        self.assertIn("; frame-ancestors 'self'\" if PINNED else", source)
        self.assertNotIn("X-Frame-Options", source)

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
