"""The canvas drawn from text without a person (`terrane.draw_text`): the
app's own page on a draft, in a headless browser, asked to draw and save."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fixture import Sandbox, remove_scratch

from terrane import agent_text, draw_text
from terrane.diagram_kinds import KINDS
from terrane.draw.browser import browser_path
from terrane.loader import read_data_file
from terrane.mcp_server import start_app
from terrane.sketch import yaml_text

#: The text the assistant is taught for each kind.
EXAMPLES = {name: kind.example for name, kind in KINDS.items()}


class TestAMachineWithNoBrowser(unittest.TestCase):
    def test_no_browser_is_said_not_raised_as_a_crash(self) -> None:
        with mock.patch.object(draw_text, "browser_path", lambda: None):
            with self.assertRaises(draw_text.NoBrowser):
                draw_text.draw("http://127.0.0.1:9", "draft-x-abc123", "A > B")

    def test_close_is_safe_when_nothing_was_opened(self) -> None:
        draw_text.close()
        draw_text.close()


@unittest.skipUnless(browser_path(), "no browser on this machine")
class TestTheHeadlessDraw(unittest.TestCase):
    """Its own app on a free port over its own scratch copy, so it runs
    beside the other test files."""

    @classmethod
    def setUpClass(cls) -> None:
        sandbox = Sandbox(seed=True)
        root = cls.root = sandbox.__enter__()
        cls.addClassCleanup(sandbox.__exit__, None, None, None)
        cls.out = Path(tempfile.mkdtemp(prefix="aac-draw-text-"))
        cls.addClassCleanup(remove_scratch, cls.out, "aac-draw-text-")
        cls.drafts = cls.out / "diagrams"
        cls.drafts.mkdir()
        served = start_app(root, cls.drafts)

        class Quiet(served.RequestHandlerClass):
            def log_message(self, *args) -> None:
                pass

        served.RequestHandlerClass = Quiet
        # A tab closed once its draw is saved leaves the app writing to
        # nobody, which it prints a traceback for.
        spoken = served.handle_error
        served.handle_error = lambda request, address: (
            None if isinstance(sys.exc_info()[1], ConnectionError) else spoken(request, address))
        cls.addClassCleanup(served.server_close)
        cls.addClassCleanup(served.shutdown)
        cls.url = "http://127.0.0.1:%d/" % served.server_address[1]
        # Sixteen test files share the machine's cores: the canvas can take a
        # minute to open under that load, which is not what is tested here.
        patience = mock.patch.object(draw_text, "TIMEOUT", 150.0)
        patience.start()
        cls.addClassCleanup(patience.stop)
        cls.addClassCleanup(draw_text.close)
        cls.count = 0

    def draft(self, kind: str) -> str:
        """A draft with nothing of the estate on it, of the kind asked for."""
        type(self).count += 1
        diagram = "draft-drawn-%06d" % self.count
        self._write(diagram, drawing=kind)
        return diagram

    def _write(self, diagram: str, **more: str) -> None:
        data = dict({"view_id": diagram, "title": "Drawn", "category": "Application", "kind": "diagram",
                     "edges": [{"via": "interfaces"}]}, **more)
        self._path(diagram).write_text(yaml_text(data), encoding="utf-8")

    def _path(self, diagram: str) -> Path:
        return self.drafts / ("%s.view.yaml" % diagram)

    def test_each_example_is_short_and_draws_as_its_own_kind(self) -> None:
        for kind, text in EXAMPLES.items():
            with self.subTest(kind=kind):
                diagram = self.draft(kind)
                got = draw_text.draw(self.url, diagram, text, kind)
                self.assertNotIn("error", got)
                # A cloud diagram and a flow chart are written the same way.
                self.assertEqual(got["reads"], "" if kind in ("cloud", "flow") else kind)
                self.assertTrue(got["keys"])
                self.assertEqual(got["kind"], kind)
                saved = read_data_file(self._path(diagram))
                self.assertEqual(saved["from_text"]["keys"], got["keys"])
                self.assertLessEqual(len(text.split("\n")), 30)
                boxes = [a for a in saved["annotations"] if a["role"] == "shape" and a["shape"] != "activation"]
                # The size the skill says reads well. A sequence's boxes are
                # who takes part, who are fewer.
                self.assertTrue((3 if kind == "sequence" else 6) <= len(boxes) <= 15, len(boxes))
                # The skill says a product's name, or its `[icon: ...]`, finds
                # the mark, so a box of the example with none would belie it.
                if kind == "cloud":
                    marks = {a["label"]: (a.get("look") or {}).get("icon") for a in boxes}
                    self.assertEqual([name for name, mark in marks.items() if not mark], [])
                    self.assertEqual((marks["Load Balancer"], marks["S3"], marks["Cache"]),
                                     ("aws/elb", "aws/s3", "aws/elasticache"))
                if kind == "uml":
                    counted = {a["relation"] for a in saved["annotations"] if a.get("multiplicity")}
                    self.assertEqual(counted, {"composition", "aggregation", "association"})

    def test_the_shapes_and_colors_no_example_uses_draw_as_taught(self) -> None:
        diagram = self.draft("flow")
        got = draw_text.draw(
            self.url, diagram,
            "A [shape: rectangle] > B [shape: hexagon] > C [shape: cylinder] > D [shape: document]\n"
            "D > E [shape: cloud] > F [shape: person]\n"
            "F > G [color: orange] > H [color: yellow] > I [color: blue] > J [color: purple] > K [color: gray]", "flow")
        self.assertNotIn("error", got)
        drawn = {a["label"]: a for a in read_data_file(self._path(diagram))["annotations"] if a["role"] == "shape"}
        self.assertEqual([drawn[n]["shape"] for n in "ABCDEF"],
                         ["rectangle", "hexagon", "cylinder", "document", "cloud", "person"])
        self.assertEqual([(drawn[n].get("look") or {}).get("fill") for n in "GHIJK"],
                         ["yellow", "yellow", "accent", "lavender", "stone"])

    def test_each_provider_s_prefix_finds_a_mark(self) -> None:
        asked = {"a": "k8s-pod", "b": "cisco-router", "c": "net-firewall", "d": "oci-autonomous-db",
                 "e": "gcp-pubsub", "f": "azure-cosmos-db"}
        diagram = self.draft("cloud")
        got = draw_text.draw(self.url, diagram, "\n".join("%s [icon: %s]" % pair for pair in asked.items()), "cloud")
        self.assertNotIn("error", got)
        drawn = {a["label"]: (a.get("look") or {}).get("icon")
                 for a in read_data_file(self._path(diagram))["annotations"]}
        self.assertEqual(drawn, {"a": "brands/k8s-pod", "b": "brands/net-router", "c": "brands/net-firewall",
                                 "d": "brands/oci-autonomous-db", "e": "gcp/pubsub", "f": "azure/cosmos-db"})

    def _drawn(self, text: str, kind: str) -> list:
        diagram = self.draft(kind)
        got = draw_text.draw(self.url, diagram, text, kind)
        self.assertNotIn("error", got)
        return read_data_file(self._path(diagram))["annotations"]

    @staticmethod
    def _boxes(items: list) -> dict:
        """Each shape and frame as [left, top, right, bottom] on the sheet."""
        by = {a["key"]: a for a in items if a["role"] != "line"}
        out = {}
        for a in by.values():
            x, y = a["at"]
            for key in a.get("in") or []:
                x, y = x + by[key]["at"][0], y + by[key]["at"][1]
            out[a["key"]] = [x, y, x + a["size"][0], y + a["size"][1]]
        return out

    def test_frames_in_frames_may_be_written_on_one_line(self) -> None:
        one = "AWS { VPC { EC2, RDS }, S3 }\nEC2 > RDS"
        many = "AWS {\n  VPC {\n    EC2, RDS\n  }\n  S3\n}\nEC2 > RDS"
        said = [[(a["role"], a.get("label"), a.get("at"), a.get("size")) for a in self._drawn(text, "cloud")]
                for text in (one, many)]
        self.assertEqual(sorted(name for role, name, _, _ in said[0] if role != "line"),
                         ["AWS", "EC2", "RDS", "S3", "VPC"])
        self.assertEqual(said[0], said[1])

    def test_a_box_in_a_provider_s_frame_has_that_provider_s_mark(self) -> None:
        items = self._drawn("AWS account {\n  VPC { Load Balancer }\n}\nAzure subscription { Database }\n"
                            "Load Balancer > Database", "cloud")
        self.assertEqual({a["label"]: a["look"]["icon"] for a in items if a["role"] == "shape"},
                         {"Load Balancer": "aws/elb", "Database": "azure/sql-database"})

    def test_a_line_s_words_keep_clear_of_the_boxes_and_each_other(self) -> None:
        # Two servers, each to two stores, every line with its words: drawn
        # middle to middle, one line's words lay on another's.
        from terrane.draw import annotations

        text = ("A server [icon: aws-ec2], B server [icon: aws-ec2]\nA server, B server > ElastiCache: cached reads\n"
                "A server, B server > RDS: SQL\nA server, B server > SQS: jobs")
        items = self._drawn(text, "cloud")
        boxes = self._boxes(items)
        tags = []
        for own in annotations.scene(items, (0.0, 0.0), {}, look="tiles"):
            if own.role != "line":
                continue
            x, y = annotations.along(own.points, own.label_at)
            wide = len(own.label) * 5 / 2
            tags.append((x - wide, y - 7, x + wide, y + 7))
        self.assertEqual(len(tags), 6)
        over = [(a, b) for i, a in enumerate(tags) for b in tags[i + 1:] + list(boxes.values())
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]]
        self.assertEqual(over, [])

    def test_a_process_line_goes_through_no_name(self) -> None:
        from terrane.draw import annotations

        items = self._drawn(EXAMPLES["process"], "process")
        boxes = self._boxes(items)
        shapes = {a["key"]: a for a in items if a["role"] == "shape"}
        # An event's or a gateway's name is under it, two lines of it.
        names = [(b[0] - 8, b[3] + 4, b[2] + 8, b[3] + 34) for b in (boxes[k] for k in shapes)
                 if b[2] - b[0] < 60]
        self.assertTrue(names)
        for own in annotations.scene(items, (0.0, 0.0), {}):
            if own.role != "line":
                continue
            walls = names + [boxes[k] for k in shapes if k not in (own.source, own.target)]
            for (ax, ay), (bx, by) in zip(own.points, own.points[1:]):
                for w in walls:
                    self.assertFalse(min(ax, bx) < w[2] and max(ax, bx) > w[0] and min(ay, by) < w[3]
                                     and max(ay, by) > w[1], (own.source, own.target, own.points, w))

    def test_a_sequence_s_blocks_stand_apart_and_its_messages_level(self) -> None:
        text = ("A > B: one\nactivate B\nB > C: two\nloop [label: again] {\n  A > B: three\n  opt [label: if so] {\n"
                "    B > B: four\n  }\n}\nalt [label: yes] {\n  B --> A: five\n} else [label: no] {\n  B --> A: six\n}")
        items = self._drawn(text, "sequence")
        boxes = self._boxes(items)
        frames = {a["label"]: boxes[a["key"]] for a in items if a["role"] == "frame"}
        loop, inner, yes, no = (frames[n] for n in ("loop [again]", "opt [if so]", "alt [yes]", "else [no]"))
        self.assertTrue(loop[0] < inner[0] and loop[1] < inner[1] and inner[2] < loop[2] and inner[3] < loop[3])
        self.assertLess(loop[3], yes[1])
        self.assertLess(yes[3], no[1])
        self.assertEqual(yes[0], no[0])
        # A message is held at the same height at both its ends, and where a
        # lifeline is a thousand tall a hundredth of it is ten.
        lines = {a["label"]: a for a in items if a["role"] == "line"}
        self.assertEqual(lines["one"]["from_at"], lines["one"]["to_at"])
        bar = next(boxes[a["key"]] for a in items if a.get("shape") == "activation")
        life = boxes[lines["one"]["to"]]
        came = life[1] + lines["one"]["to_at"][1] * (life[3] - life[1])
        self.assertTrue(bar[1] <= came < bar[1] + 10, (bar, came))

    def test_a_decision_is_as_wide_as_its_words(self) -> None:
        items = self._drawn("Start [shape: oval] > Customers affected? [shape: diamond] > Done [shape: oval]", "flow")
        wide = {a["label"]: a["size"][0] for a in items if a["role"] == "shape"}
        self.assertGreater(wide["Customers affected?"] * 0.68, len("Customers affected?") * 7)
        self.assertLess(wide["Done"], wide["Customers affected?"])

    def test_a_step_of_a_flow_chart_has_no_logo_unasked(self) -> None:
        items = self._drawn("Backup > Lambda > Email the team [icon: mail]", "flow")
        self.assertEqual({a["label"]: (a.get("look") or {}).get("icon") for a in items if a["role"] == "shape"},
                         {"Backup": None, "Lambda": None, "Email the team": "mail"})

    def test_a_revised_drawing_starts_where_the_old_one_did(self) -> None:
        for kind, texts in (("cloud", ("Users > S3", "Users > CloudFront > S3")), ("er", ("a { id }", "a { id }\nb { id }"))):
            with self.subTest(kind=kind):
                diagram, corners = self.draft(kind), []
                for text in texts:
                    self.assertNotIn("error", draw_text.draw(self.url, diagram, text, kind))
                    boxes = self._boxes(read_data_file(self._path(diagram))["annotations"]).values()
                    corners.append((min(b[0] for b in boxes), min(b[1] for b in boxes)))
                self.assertEqual(corners[0], corners[1])

    #: Two frames of one name each, the names of two words: by their look
    #: alone, lines of a table's columns.
    FRAMES = "Public tier {\n  Load Balancer\n}\nData tier {\n  Orders database\n}"

    def test_frames_of_one_name_each_stay_frames_on_a_cloud_diagram(self) -> None:
        diagram = self.draft("cloud")
        got = draw_text.draw(self.url, diagram, self.FRAMES, "cloud")
        self.assertNotIn("error", got)
        self.assertEqual(got["kind"], "cloud")
        items = read_data_file(self._path(diagram))["annotations"]
        self.assertEqual(sorted(a["role"] for a in items), ["frame", "frame", "shape", "shape"])
        # Each shape as its two corners: [left, top, right, bottom].
        by = {a["label"]: a["at"] + [a["at"][0] + a["size"][0], a["at"][1] + a["size"][1]] for a in items}
        for name, frame in (("Load Balancer", "Public tier"), ("Orders database", "Data tier")):
            box, around = by[name], by[frame]
            self.assertTrue(around[0] <= box[0] and box[2] <= around[2], (name, box, around))
            self.assertTrue(around[1] <= box[1] and box[3] <= around[3], (name, box, around))

    def test_with_no_kind_or_asked_for_as_entities_they_still_read_as_tables(self) -> None:
        for kind in ("", "er"):
            with self.subTest(kind=kind):
                diagram = self.draft("er")
                if not kind:
                    self._write(diagram)
                got = draw_text.draw(self.url, diagram, self.FRAMES, kind)
                self.assertNotIn("error", got)
                self.assertEqual((got["reads"], got["kind"]), ("er", "er"))
                items = read_data_file(self._path(diagram))["annotations"]
                self.assertEqual([a["shape"] for a in items], ["entity", "entity"])

    def _refused_as_another_kind(self, diagram: str, text: str, kind: str, reads: str) -> str:
        before = self._path(diagram).read_bytes()
        got = draw_text.draw(self.url, diagram, text, kind)
        self.assertEqual((got.get("reads"), got.get("asked")), (reads, kind), got)
        self.assertNotIn("unreachable", got)
        self.assertEqual(self._path(diagram).read_bytes(), before)
        return got["error"]

    def test_boxes_and_lines_asked_for_as_entities_are_refused(self) -> None:
        diagram = self.draft("er")
        self._write(diagram)
        said = self._refused_as_another_kind(diagram, "A > B > C", "er", "")
        self.assertIn("boxes and lines", said)
        self.assertIn("an entity relationship diagram", said)

    def test_a_draft_that_says_entities_has_boxes_and_lines_refused_by_the_reader(self) -> None:
        # The canvas reads a text that could be two things as what the diagram
        # already is, so the refusal is the entity reader's, not this one's.
        diagram = self.draft("er")
        before = self._path(diagram).read_bytes()
        got = draw_text.draw(self.url, diagram, "A > B > C", "er")
        self.assertIn("Not an entity nor a relationship", got["error"])
        self.assertEqual(self._path(diagram).read_bytes(), before)

    def test_a_sequence_asked_for_as_a_cloud_diagram_is_refused(self) -> None:
        said = self._refused_as_another_kind(self.draft("cloud"), EXAMPLES["sequence"], "cloud", "sequence")
        self.assertIn("a sequence diagram", said)
        self.assertIn("a cloud architecture diagram", said)

    def test_new_text_replaces_what_the_old_text_drew(self) -> None:
        diagram = self.draft("flow")
        first = draw_text.draw(self.url, diagram, "A > B > C")
        second = draw_text.draw(self.url, diagram, "D > E")
        self.assertNotIn("error", second)
        saved = read_data_file(self._path(diagram))
        self.assertEqual({a["key"] for a in saved["annotations"]}, set(second["keys"]))
        self.assertLess(len(second["keys"]), len(first["keys"]))

    # ---- the canvas saves on its own before the text is drawn ----
    # Such a save carries no text, so the server holds it as a person's while
    # the draft is marked, and the page then kept back its drawing as well.

    PROCESS = ("Start [type: event] > Review order [type: activity]\nReview order > Approved? [type: gateway]\n"
               "Approved? > Ship [type: activity]\nShip > Done [type: event]")

    def _drawer(self, diagram: str, text: str, kind: str) -> dict:
        return draw_text.draw(self.url, diagram, text, kind)

    def _change(self, diagram: str, text: str) -> dict:
        return agent_text.change_text(self.root, self.out, diagram, text, drawer=self._drawer)

    def test_a_process_with_no_kind_asked_for_is_drawn(self) -> None:
        # The kind is read off the text and saved before the layout answers.
        got = agent_text.draw_diagram(self.root, self.out, "Orders", self.PROCESS, "", drawer=self._drawer)
        self.assertEqual((got["state"], got.get("drawn"), got.get("kind")), ("drawn", True, "process"), got)
        plain = agent_text.draw_diagram(self.root, self.out, "Plain", "A > B", "", drawer=self._drawer)
        # The canvas says no kind of a plain text, so this too is read anew.
        got = self._change(plain["diagram"], self.PROCESS)
        self.assertEqual((got["state"], got.get("drawn"), got.get("text")), ("drawn", True, self.PROCESS), got)

    def test_a_text_beside_a_record_not_yet_placed_is_drawn(self) -> None:
        # Opened, the canvas gives the new record a place and saves it.
        diagram = agent_text.draw_diagram(self.root, self.out, "Beside", "A > B", "flow",
                                          drawer=self._drawer)["diagram"]
        data = read_data_file(self._path(diagram))
        data.update(scope={"pin": ["SYS-GL", "SYS-CORE-LEDGER"]}, positions={"SYS-GL": [10, 400]})
        self._path(diagram).write_text(yaml_text(data), encoding="utf-8")
        got = self._change(diagram, "A > B > C")
        self.assertEqual((got["state"], got.get("drawn"), got.get("text")), ("drawn", True, "A > B > C"), got)
        saved = read_data_file(self._path(diagram))
        self.assertEqual(len(saved["from_text"]["keys"]), 5)
        self.assertIn("SYS-CORE-LEDGER", " ".join(saved["positions"]))

    def test_a_draw_goes_by_the_file_and_not_by_what_an_earlier_one_left(self) -> None:
        # The browser is kept, and the canvas keeps a diagram's kind and text
        # in its storage by id: a draft written anew under the same id was
        # drawn as the kind the last one had.
        diagram = self.draft("er")
        # No kind in the file, so the canvas reads it off the text and keeps it.
        self._write(diagram)
        self.assertEqual(draw_text.draw(self.url, diagram, EXAMPLES["er"])["kind"], "er")
        self._write(diagram)
        got = draw_text.draw(self.url, diagram, EXAMPLES["flow"])
        self.assertEqual(got["kind"], "flow")

    def test_a_text_the_reader_refuses_is_its_own_error(self) -> None:
        diagram = self.draft("uml")
        before = self._path(diagram).read_text(encoding="utf-8")
        got = draw_text.draw(self.url, diagram, "classDiagram\nclass {")
        self.assertIn("error", got)
        self.assertNotIn("unreachable", got)
        self.assertEqual(self._path(diagram).read_text(encoding="utf-8"), before)

    def test_a_page_that_comes_up_without_its_canvas_is_opened_once_more(self) -> None:
        """A script of the page that did not load on a busy machine was told
        to the person as a diagram that did not open."""
        class Page:
            def __init__(self, *ready):
                self.ready, self.went = list(ready), []

            def send(self, _method, url):
                self.went.append(url)
                return {}

            def wait_for(self, *_args, **_more):
                pass

            def evaluate(self, _expression):
                return ""

            def await_js(self, expression, _timeout):
                return self.ready.pop(0) if "Ready" in expression else {"keys": ["a"], "kind": "flow"}

        page = Page(False, True)
        self.assertEqual(draw_text._draw_on(page, "app", "A > B", "flow")["keys"], ["a"])
        self.assertEqual(page.went, ["app", "about:blank", "app"])
        page = Page(False, False)
        self.assertTrue(draw_text._draw_on(page, "app", "A > B", "flow")["unreachable"])
        self.assertEqual(page.ready, [])

    def test_an_app_that_is_not_there_is_unreachable(self) -> None:
        got = draw_text.draw("http://127.0.0.1:9", "draft-x-abc123", "A > B")
        self.assertTrue(got["unreachable"])
        self.assertIn("error", got)

    def test_a_diagram_that_is_not_there_is_unreachable(self) -> None:
        got = draw_text.draw(self.url, "draft-nowhere-000000", "A > B")
        self.assertTrue(got["unreachable"])

    def test_a_draw_out_of_time_is_unreachable(self) -> None:
        diagram = self.draft("flow")
        before = self._path(diagram).read_text(encoding="utf-8")
        with mock.patch.object(draw_text, "TIMEOUT", 0.01):
            got = draw_text.draw(self.url, diagram, "A > B")
        self.assertTrue(got["unreachable"])
        self.assertEqual(self._path(diagram).read_text(encoding="utf-8"), before)

    def test_a_browser_that_died_is_opened_again(self) -> None:
        self.assertNotIn("error", draw_text.draw(self.url, self.draft("flow"), "A > B"))
        died = draw_text._browser.process
        died.kill()
        died.wait(timeout=120)  # a busy machine takes its time ending one
        self.assertNotIn("error", draw_text.draw(self.url, self.draft("flow"), "A > B"))
        self.assertIsNot(draw_text._browser.process, died)
        draw_text.close()
        draw_text.close()
        self.assertIsNone(draw_text._browser)


if __name__ == "__main__":
    unittest.main()
