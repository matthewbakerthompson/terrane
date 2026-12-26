"""The app served for a team: a save is a commit on the remote before it is
answered, and one that cannot get there is not saved.

Real requests over HTTP, to the app's own handler, on a clone made by
`team.clone` from a bare repository. Both are in the test's scratch folder,
and `TEAM` never points anywhere else: undoing a save runs `git reset --hard`
and `git clean`. The estate is a handful of records, so that each request
is quick.
"""

from __future__ import annotations

import base64
import hashlib
import importlib
import inspect
import io
import json
import re
import sys
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any, Dict, Optional, Set, Tuple
from unittest import mock

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE.parent))

from _fixture import REPO  # noqa: E402
from terrane import team  # noqa: E402
from terrane.modules import load_modules  # noqa: E402
from test_app_served import ServedApp  # noqa: E402
from test_team import _Remote, git, put, read  # noqa: E402

HEADER = "X-Terrane-User"
CONFIG = "10_MODEL/model.yaml"
ONE = "10_MODEL/systems/SYS-ONE.yaml"
UNIT = "10_MODEL/org_units/ORG-A.yaml"
SECRET = "10_MODEL/systems/secrets.yaml"

_SYSTEM = "system_id: %s\nname: %s\nstatus: Active\nowner_org_id: ORG-A\ncriticality: Low\n"
_VIEW = "view_id: %s\ntitle: %s\ncategory: Application\nkind: diagram\nscope: {include: [{type: systems}]}\n"

#: Where each POST route stands on a team server. A route a later change adds
#: fails `test_every_post_route_is_placed` until it is put in one of them.
COMMITTED: Set[str] = {
    "/api/canvas/save", "/api/canvas/styles", "/api/canvas/record", "/api/canvas/block", "/api/assemble/create",
    "/api/module/save", "/api/records/set", "/api/records/undo", "/api/sources/bring-in", "/api/adopt/write",
    "/api/view/save", "/api/view/delete", "/api/view/membership", "/api/view/compose", "/api/archetype/save",
    "/api/archetype/delete", "/api/block/add", "/api/entity/source/save", "/api/relate", "/api/unrelate",
    "/api/save", "/api/delete", "/api/instantiate",
}
OFF: Set[str] = {
    "/api/render", "/api/project/guard", "/api/canvas/keep", "/api/estate/open", "/api/estate/start",
    "/api/estate/join", "/api/import",
}
WRITES_NOTHING: Set[str] = {
    "/api/archetype/compose", "/api/canvas/kit", "/api/assemble/preview", "/api/sketch/view", "/api/sketch/module",
    "/api/sources/read", "/api/sources/words", "/api/sources/preview", "/api/sources/discard", "/api/adopt/read",
    "/api/adopt/discard", "/api/regroup/options", "/api/view/preview", "/api/archetype/preview", "/api/block/preview",
    "/api/team/propose",
}
#: Writes by taking in what others pushed, not as a person's save: `TestLatest`.
TEAM_OWN: Set[str] = {"/api/team/latest"}
PLACES: Dict[str, Set[str]] = {"COMMITTED": COMMITTED, "OFF": OFF, "WRITES_NOTHING": WRITES_NOTHING,
                               "TEAM_OWN": TEAM_OWN}


def _file(name: str, text: str) -> dict:
    return {"name": name, "data": base64.b64encode(text.encode("utf-8")).decode("ascii")}


class _TeamServed(_Remote):
    """The app on a clone of its own for each test, one server for the class."""

    FILES = {
        CONFIG: "name: Contoso\nshipped_library: package\n",
        UNIT: "org_unit_id: ORG-A\nname: Unit A\nstatus: Active\n",
        ONE: _SYSTEM % ("SYS-ONE", "One"),
        "10_MODEL/systems/SYS-TWO.yaml": _SYSTEM % ("SYS-TWO", "Two"),
        "30_VIEWS/all-systems.view.yaml": _VIEW % ("all-systems", "All systems"),
        ".gitignore": "70_ARTIFACTS/\nsecrets.*\n",
    }

    _send, _get, _post = ServedApp._send, ServedApp._get, ServedApp._post

    @classmethod
    def setUpClass(cls) -> None:
        sys.path.insert(0, str(REPO / "80_APP" / "app"))
        import server

        cls.server = importlib.reload(server)
        cls.httpd = cls.server.Server(("127.0.0.1", 0), cls.server.Handler)
        cls.port = cls.httpd.server_address[1]
        cls._thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls._thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def setUp(self) -> None:
        super().setUp()
        self.team = self.working()
        self.addCleanup(self._let_go)
        for name, value in (("REPO_ROOT", self.team.root), ("PINNED", True), ("USER_HEADER", HEADER),
                            ("TEAM", self.team), ("ALLOWED_HOSTS", set(self.server.ALLOWED_HOSTS)),
                            ("DRAFTS", None)):
            self._patch(self.server, name, value)
        self._patch(self.server.Handler, "log_message", lambda *_args: None)

    def _patch(self, target: Any, name: str, value: Any) -> None:
        patch = mock.patch.object(target, name, value)
        patch.start()
        self.addCleanup(patch.stop)

    def _let_go(self) -> None:
        for token in list(self.server._STAGED):
            self.server._unstage(token)
        self.server._forget_the_model()

    # ---- asking ---------------------------------------------------------------

    def ask(self, path: str, body: Optional[dict] = None, user: str = "Ada Lovelace") -> Tuple[int, dict]:
        """A GET, or a POST when there is a body, by `user`."""
        if body is None:
            status, said = self._send("GET", path, headers={HEADER: user})
        else:
            status, said = self._post(path, body, headers={HEADER: user})
        return status, json.loads(said)

    def rename(self, name: str, user: str = "Ada Lovelace", system: str = "SYS-ONE") -> Tuple[int, dict]:
        return self.ask("/api/save", {"type": "systems", "id": system, "patch": True, "values": {"name": name}}, user)

    def name_of_one(self) -> str:
        status, said = self.ask("/api/entity?id=SYS-ONE")
        self.assertEqual(status, 200, said)
        return said["record"]["name"]

    def authors(self) -> list:
        """Newest first, the seed's own commit left out."""
        return git("log", "--format=%an", "main..terrane/working", cwd=self.remote).splitlines()

    def assertAsItWas(self, before: str) -> None:
        self.assertEqual(self.on_remote(), before)
        self.assertEqual(git("rev-parse", "HEAD", cwd=self.team.root), before)
        self.assertEqual(git("status", "--porcelain", "--ignored", cwd=self.team.root), "")


class TestASave(_TeamServed):
    def test_a_save_through_the_app_is_a_commit_by_the_person_in_the_header(self) -> None:
        status, said = self.rename("Uno")
        self.assertEqual(status, 200, said)
        self.assertEqual(self.authors(), ["Ada Lovelace"])
        self.assertIn("name: Uno", git("show", "terrane/working:" + ONE, cwd=self.remote))
        message = git("log", "-1", "--format=%B", "terrane/working", cwd=self.remote)
        self.assertEqual(message, "%s\n\n%s" % (self.server.TEAM_SENTENCES["/api/save"], ONE))
        self.assertEqual(self.name_of_one(), "Uno")

    def test_a_removed_record_is_removed_on_the_remote(self) -> None:
        status, said = self.ask("/api/delete", {"id": "SYS-TWO"})
        self.assertEqual(status, 200, said)
        self.assertNotIn("10_MODEL/systems/SYS-TWO.yaml", self.remote_files())

    def test_two_people_saving_in_turn_are_two_authors(self) -> None:
        self.assertEqual(self.rename("Uno")[0], 200)
        self.assertEqual(self.rename("Eins", "grace@example.com")[0], 200)
        self.assertEqual(self.authors(), ["grace@example.com", "Ada Lovelace"])

    def test_saves_sent_together_each_keep_their_own_author(self) -> None:
        answers = {}

        def save(user: str, system: str) -> None:
            answers[user] = self.rename("By " + user, user, system)[0]

        both = [threading.Thread(target=save, args=pair) for pair in (("Ada", "SYS-ONE"), ("Grace", "SYS-TWO"))]
        for thread in both:
            thread.start()
        for thread in both:
            thread.join()
        self.assertEqual(answers, {"Ada": 200, "Grace": 200})
        for user, path in (("Ada", ONE), ("Grace", "10_MODEL/systems/SYS-TWO.yaml")):
            said = git("log", "--format=%an", "main..terrane/working", "--", path, cwd=self.remote)
            self.assertEqual(said, user)

    def test_a_read_makes_no_commit(self) -> None:
        before = self.on_remote()
        paths = sorted(path for method, path in self.server.ROUTES if method == "GET")
        for path in paths + ["/", "/healthz", "/api/svg?view=all-systems", "/api/adopt/picture", "/api/export/estate"]:
            # What each makes of a missing parameter is its own; it answers.
            status, _ = self._send("GET", path, headers={HEADER: "Ada"})
            self.assertLess(status, 500, path)
        self.assertAsItWas(before)

    def test_the_message_names_twenty_files_and_counts_the_rest(self) -> None:
        paths = ["10_MODEL/systems/S-%02d.yaml" % number for number in range(23)]
        said = self.server._team_message("/api/a-route-with-no-sentence", paths).split("\n")
        self.assertEqual(said, ["Changed the estate", ""] + paths[:20] + ["and 3 more"])
        self.assertEqual(self.server._team_message("/api/save", paths[:20]).split("\n")[2:], paths[:20])

    def test_every_committed_route_has_a_sentence(self) -> None:
        self.assertEqual(set(self.server.TEAM_SENTENCES), COMMITTED)


class TestThePageCountsTheSameSaves(_TeamServed):
    def test_the_page_names_the_routes_that_commit(self) -> None:
        """The page counts a save at once, by the route it posted to: one
        missing there leaves Propose a minute behind."""
        app_js = (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")
        listed = app_js.split("var TEAM_SAVES = [", 1)[1].split("];", 1)[0]
        self.assertEqual({"/api/" + name for name in re.findall(r'"([a-z/-]+)"', listed)},
                         set(self.server.TEAM_SENTENCES))


class TestNotSaved(_TeamServed):
    def test_a_push_that_fails_is_answered_not_saved_and_the_next_read_is_the_old_one(self) -> None:
        before = self.on_remote()
        away = self.tmp / "away.git"
        self.remote.rename(away)
        status, said = self.rename("Uno")
        self.assertEqual((status, said["saved"]), (503, False))
        self.assertTrue(said["error"].startswith("not saved: "), said)
        self.assertNotIn("remote.git", said["error"])
        self.assertEqual(self.name_of_one(), "One")
        away.rename(self.remote)
        self.assertAsItWas(before)
        self.assertEqual(self.rename("Eins")[0], 200)
        self.assertEqual(self.name_of_one(), "Eins")
        self.assertEqual(self.authors(), ["Ada Lovelace"])

    def test_a_branch_moved_by_hand_says_get_latest(self) -> None:
        theirs = self.push(self.colleague("terrane/working"), "10_MODEL/systems/SYS-NEW.yaml",
                           _SYSTEM % ("SYS-NEW", "New"))
        status, said = self.rename("Uno")
        self.assertEqual((status, said["saved"]), (503, False))
        self.assertTrue(said["error"].endswith("press Get latest"), said)
        self.assertEqual(self.on_remote(), theirs)
        self.assertEqual(self.name_of_one(), "One")

    def test_a_name_the_repository_ignores_is_refused(self) -> None:
        before = self.on_remote()
        values = {"name": "Secrets", "status": "Active", "owner_org_id": "ORG-A", "criticality": "Low"}
        status, said = self.ask("/api/save", {"type": "systems", "id": "secrets", "values": values})
        self.assertEqual((status, said["saved"]), (409, False))
        self.assertIn("ignores", said["error"])
        self.assertIn(SECRET, said["error"])
        self.assertAsItWas(before)
        self.assertEqual(self.ask("/api/entity?id=secrets")[0], 404)

    def _fails_once_after_the_write(self, name: str):
        """`TEAM`'s method `name` failing the first time it is asked with the
        route's change on the disk, as a `git status` that times out does."""
        real, failed = getattr(self.team, name), []

        def method(*args):
            if not failed and "name: One" not in read(self.team.root, ONE):
                failed.append(True)
                raise team.TeamError("git status took longer than 60 seconds")
            return real(*args)

        return mock.patch.object(self.team, name, method)

    def assertNothingOfAdasGoesOut(self) -> None:
        """Ada's change is gone, and Grace's next commit holds only her own."""
        self.assertEqual(self.rename("Zwei", "Grace", "SYS-TWO")[0], 200)
        self.assertEqual(self.name_of_one(), "One")
        said = git("log", "--format=%an", "--name-only", "main..terrane/working", cwd=self.remote)
        self.assertEqual(said.split(), ["Grace", "10_MODEL/systems/SYS-TWO.yaml"])

    def test_git_failing_right_after_the_route_leaves_nothing_for_the_next_person(self) -> None:
        for name in ("changed", "_head", "_ignored"):
            with self.subTest(fails=name):
                with self._fails_once_after_the_write(name):
                    status, said = self.rename("Uno", "Ada")
                self.assertEqual((status, said["saved"]), (503, False))
                self.assertEqual(said["error"], "not saved: git status took longer than 60 seconds")
                self.assertEqual(self.name_of_one(), "One")
                self.assertAsItWas(self.on_remote())
        self.assertNothingOfAdasGoesOut()

    def test_git_failing_after_a_route_that_raised_leaves_nothing_either(self) -> None:
        with self._broken(self.server.ApiError("no", 418)), self._fails_once_after_the_write("changed"):
            self.assertEqual(self.rename("Uno"), (418, {"error": "no"}))
        self.assertAsItWas(self.on_remote())
        self.assertNothingOfAdasGoesOut()

    def test_a_clone_that_is_not_clean_is_cleaned_before_the_route(self) -> None:
        self.assertEqual(self.name_of_one(), "One")
        put(self.team.root, ONE, _SYSTEM % ("SYS-ONE", "Left behind"))
        with self.assertLogs("terrane.team", "WARNING") as logged:
            self.assertNothingOfAdasGoesOut()
        self.assertIn(ONE, logged.output[0])

    def test_no_route_runs_on_a_clone_that_cannot_be_cleaned(self) -> None:
        put(self.team.root, ONE, _SYSTEM % ("SYS-ONE", "Left behind"))
        ran = []
        with mock.patch.dict(self.server.ROUTES, {("POST", "/api/save"): lambda _query, _body: ran.append(True)}), \
                mock.patch.object(self.team, "undo", side_effect=team.TeamError("git clean failed: held")), \
                self.assertLogs("terrane.team", "WARNING"):
            status, said = self.rename("Uno")
        self.assertEqual((status, said), (503, {"error": "not saved: git clean failed: held", "saved": False}))
        self.assertEqual(ran, [])

    def test_a_save_that_cannot_be_put_back_is_put_back_before_the_next(self) -> None:
        away = self.tmp / "away.git"
        self.remote.rename(away)
        with mock.patch.object(self.team, "undo", side_effect=team.TeamError("git clean failed: held")), \
                self.assertLogs("terrane.team", "ERROR") as logged:
            status, said = self.rename("Uno", "Ada")
        self.assertEqual((status, said["saved"]), (503, False))
        self.assertIn("git push failed", said["error"])
        self.assertIn("git clean failed: held", logged.output[0])
        away.rename(self.remote)
        self.assertNothingOfAdasGoesOut()

    def test_another_branch_checked_out_is_not_saved(self) -> None:
        before = self.on_remote()
        git("checkout", "-q", "main", cwd=self.team.root)
        status, said = self.rename("Uno")
        self.assertEqual((status, said["saved"]), (503, False))
        self.assertTrue(said["error"].startswith("not saved: "), said)
        self.assertIn("terrane/working", said["error"])
        self.assertAsItWas(before)
        self.assertEqual(self.name_of_one(), "One")

    def _broken(self, error: Exception):
        def route(_query, _body):
            put(self.team.root, ONE, _SYSTEM % ("SYS-ONE", "Half done"))
            put(self.team.root, "10_MODEL/systems/SYS-HALF.yaml", _SYSTEM % ("SYS-HALF", "Half"))
            put(self.team.root, SECRET, "half\n")
            raise error

        return mock.patch.dict(self.server.ROUTES, {("POST", "/api/save"): route})

    def test_a_route_that_raises_leaves_nothing_behind(self) -> None:
        before = self.on_remote()
        with self._broken(RuntimeError("broke")), mock.patch.object(self.server.traceback, "print_exc"):
            self.assertEqual(self.rename("Uno"), (500, {"error": "the app could not do that; the reason is in its log"}))
        self.assertAsItWas(before)
        self.assertEqual(self.name_of_one(), "One")
        # A route's own refusal is answered as it always was.
        with self._broken(self.server.ApiError("no", 418)):
            self.assertEqual(self.rename("Uno"), (418, {"error": "no"}))
        self.assertAsItWas(before)
        self.assertEqual(self.rename("Uno")[0], 200)
        self.assertEqual(self.remote_files().count(ONE), 1)
        self.assertNotIn("10_MODEL/systems/SYS-HALF.yaml", self.remote_files())


class _Told(threading.Condition):
    """A condition that says each time somebody is about to wait on it, so
    that a test can go on once a request is known to be waiting."""

    def __init__(self) -> None:
        super().__init__()
        self.waits = threading.Semaphore(0)

    def wait(self, timeout: Optional[float] = None) -> bool:
        self.waits.release()
        return super().wait(timeout)


#: Far longer than any wait here: reached only by a test that has failed.
LONG = 60


class _Threads:
    """Threads that hand back what they were answered."""

    def __init__(self) -> None:
        self.answers: Dict[str, Any] = {}
        self._running: list = []

    def start(self, name: str, ask: Any) -> threading.Thread:
        def run() -> None:
            self.answers[name] = ask()

        thread = threading.Thread(target=run, daemon=True, name=name)
        self._running.append(thread)
        thread.start()
        return thread

    def finish(self) -> Dict[str, Any]:
        for thread in self._running:
            thread.join(LONG)
            if thread.is_alive():
                raise AssertionError("%s never finished" % thread.name)
        return self.answers


class TestTheGate(unittest.TestCase):
    """`_Gate`: many read at once, one writes alone, and the one who waits to
    write is let in before those who come to read after."""

    def setUp(self) -> None:
        sys.path.insert(0, str(REPO / "80_APP" / "app"))
        import server

        self.gate = server._Gate()
        self.gate._changed = self.told = _Told()
        self.threads = _Threads()
        self.steps: list = []
        self.leave = threading.Event()

    def someone_waits(self) -> None:
        self.assertTrue(self.told.waits.acquire(timeout=LONG), "nobody waited")

    def inside(self, side: Any, name: str) -> None:
        """In a thread, `name` on that side of the gate until `leave`."""
        came = threading.Event()

        def stay() -> None:
            with side():
                came.set()
                self.leave.wait(LONG)
                self.steps.append(name)

        self.threads.start(name, stay)
        self.assertTrue(came.wait(LONG), name)

    def then(self, side: Any, name: str) -> None:
        """In a thread, `name` who has to wait for that side."""

        def step() -> None:
            with side():
                self.steps.append(name)

        self.threads.start(name, step)
        self.someone_waits()

    def test_two_read_at_once(self) -> None:
        both = threading.Barrier(2, timeout=LONG)

        def read() -> int:
            with self.gate.shared():
                return both.wait()

        self.threads.start("one", read)
        self.threads.start("two", read)
        self.assertEqual(sorted(self.threads.finish().values()), [0, 1])

    def test_a_reader_waits_for_the_writer(self) -> None:
        self.inside(self.gate.alone, "writes")
        self.then(self.gate.shared, "reads")
        self.leave.set()
        self.threads.finish()
        self.assertEqual(self.steps, ["writes", "reads"])

    def test_a_writer_waits_for_the_reader_and_goes_before_the_next_one(self) -> None:
        self.inside(self.gate.shared, "reads")
        self.then(self.gate.alone, "writes")
        self.then(self.gate.shared, "reads after")
        self.leave.set()
        self.threads.finish()
        self.assertEqual(self.steps, ["reads", "writes", "reads after"])

    def test_two_do_not_write_at_once(self) -> None:
        self.inside(self.gate.alone, "first")
        self.then(self.gate.alone, "second")
        self.leave.set()
        self.threads.finish()
        self.assertEqual(self.steps, ["first", "second"])

    def test_what_is_raised_inside_leaves_it_open(self) -> None:
        for side in (self.gate.alone, self.gate.shared):
            with self.assertRaises(KeyError), side():
                raise KeyError
        with self.gate.alone():
            pass
        with self.gate.shared():
            pass
        self.assertFalse(self.told.waits.acquire(blocking=False), "somebody waited")

    def test_a_writer_that_gives_up_waiting_lets_the_readers_in(self) -> None:
        with mock.patch.object(self.told, "wait_for", side_effect=KeyboardInterrupt), \
                self.assertRaises(KeyboardInterrupt), self.gate.alone():
            self.fail("it went in")
        with self.gate.shared():
            pass
        self.assertFalse(self.told.waits.acquire(blocking=False), "the reader waited")


class TestAReadWaitsForASave(_TeamServed):
    """Between a write and its push the files hold a change that may yet be
    called not saved. Somebody who read them then could save the whole record,
    and commit the other's refused change under their own name."""

    #: Each door a GET comes in by: a route, the two pictures' and the export's.
    READS = ("/api/entity?id=SYS-ONE", "/api/svg?view=all-systems", "/api/adopt/picture", "/api/export/estate")

    def setUp(self) -> None:
        super().setUp()
        self.gate = self.server._Gate()
        self.gate._changed = self.told = _Told()
        self._patch(self.server, "_GATE", self.gate)
        self.threads = _Threads()
        #: The files are written, and the push may go.
        self.written, self.go = threading.Event(), threading.Event()
        self.addCleanup(self.go.set)

    def someone_waits(self) -> None:
        self.assertTrue(self.told.waits.acquire(timeout=LONG), "the request did not wait")

    def hold_the_push(self, error: Optional[Exception] = None) -> None:
        real = self.team._send

        def send() -> None:
            self.written.set()
            self.go.wait(LONG)
            if error is not None:
                raise error
            real()

        self._patch(self.team, "_send", send)

    def save_held(self) -> None:
        """A save by Ada, stopped between its write and its push."""
        self.threads.start("save", lambda: self.rename("Uno", "Ada"))
        self.assertTrue(self.written.wait(LONG))
        self.assertIn("name: Uno", read(self.team.root, ONE))

    def test_a_read_waits_for_the_push_and_has_what_was_pushed(self) -> None:
        self.hold_the_push()
        self.save_held()
        self.threads.start("read", self.name_of_one)
        self.someone_waits()
        self.go.set()
        answers = self.threads.finish()
        self.assertEqual((answers["save"][0], answers["read"]), (200, "Uno"))

    def test_a_read_never_has_what_was_put_back(self) -> None:
        self.hold_the_push(team.TeamError("git push failed: held"))
        self.save_held()
        self.threads.start("read", self.name_of_one)
        self.someone_waits()
        self.go.set()
        answers = self.threads.finish()
        self.assertEqual((answers["save"][0], answers["read"]), (503, "One"))

    def test_every_door_waits_and_the_health_and_the_page_do_not(self) -> None:
        self.hold_the_push()
        self.save_held()
        for path in self.READS:
            self.threads.start(path, lambda path=path: self._send("GET", path, headers={HEADER: "Grace"})[0])
            self.someone_waits()
        # The counts wait for the save too, and hold up nobody meanwhile.
        self.threads.start("/api/team", lambda: self.ask("/api/team", user="Grace")[0])
        self.assertEqual(self._get("/healthz"), (200, b"ok"))
        self.assertEqual(self._get("/")[0], 200)
        self.assertEqual(self.threads.answers, {})
        self.go.set()
        answers = self.threads.finish()
        self.assertEqual({answers[path] < 500 for path in self.READS}, {True})
        self.assertEqual(answers["/api/team"], 200)

    def _slow_read(self, came: Any) -> None:
        real = self.server.ROUTES[("GET", "/api/entity")]

        def route(query: dict, body: dict) -> Any:
            if query["id"] == ["SYS-TWO"]:
                came()
            return real(query, body)

        patch = mock.patch.dict(self.server.ROUTES, {("GET", "/api/entity"): route})
        patch.start()
        self.addCleanup(patch.stop)

    def test_two_reads_are_answered_at_the_same_time(self) -> None:
        both = threading.Barrier(2, timeout=LONG)
        self._slow_read(both.wait)
        for name in ("one", "two"):
            self.threads.start(name, lambda: self.ask("/api/entity?id=SYS-TWO")[0])
        self.assertEqual(self.threads.finish(), {"one": 200, "two": 200})

    def test_a_save_goes_before_the_reads_that_come_after_it(self) -> None:
        came = threading.Event()

        def stay() -> None:
            came.set()
            self.go.wait(LONG)

        self._slow_read(stay)
        self.threads.start("early", lambda: self.ask("/api/entity?id=SYS-TWO")[0])
        self.assertTrue(came.wait(LONG))
        self.threads.start("save", lambda: self.rename("Uno")[0])
        self.someone_waits()
        self.threads.start("late", self.name_of_one)
        self.someone_waits()
        self.go.set()
        self.assertEqual(self.threads.finish(), {"early": 200, "save": 200, "late": "Uno"})

    def test_a_slow_browser_holds_up_no_save(self) -> None:
        """The answer is sent once the gate is let go: taking it can last as
        long as the person's network does."""
        inside, real = [], self.server.Handler._send

        def send(handler: Any, *args: Any, **named: Any) -> None:
            inside.append((self.gate._readers, self.gate._writing))
            real(handler, *args, **named)

        self._patch(self.server.Handler, "_send", send)
        for path in self.READS:
            self._send("GET", path, headers={HEADER: "Ada"})
        self.assertEqual(self.rename("Uno")[0], 200)
        self.assertEqual(set(inside), {(0, False)})

    def test_an_ordinary_apps_read_never_waits(self) -> None:
        self._patch(self.server, "TEAM", None)
        with self.gate.alone():
            for path in self.READS:
                self.assertLess(self._send("GET", path, headers={HEADER: "Ada"})[0], 500, path)
            self.assertEqual(self.name_of_one(), "One")
        self.assertFalse(self.told.waits.acquire(blocking=False), "somebody waited")

    def test_a_read_waits_for_get_latest_but_not_for_its_fetch(self) -> None:
        self.push(self.colleague("main"), ONE, _SYSTEM % ("SYS-ONE", "By review"))
        real, meanwhile = self.team._fetch, []

        def fetch(*limit: int) -> None:
            meanwhile.append(self.name_of_one())
            real(*limit)

        self._patch(self.team, "_fetch", fetch)
        self.hold_the_push()
        self.threads.start("latest", lambda: self.ask("/api/team/latest", {}))
        self.assertTrue(self.written.wait(LONG))
        self.assertIn("name: By review", read(self.team.root, ONE))
        self.threads.start("read", self.name_of_one)
        self.someone_waits()
        self.go.set()
        answers = self.threads.finish()
        self.assertEqual((meanwhile, answers["latest"], answers["read"]), (["One"], (200, {"taken": 1}), "By review"))


class TestTheLogSaysWhyASaveFailed(_TeamServed):
    def test_a_rule_of_the_remotes_is_in_the_persons_sentence_and_in_the_log(self) -> None:
        hook = self.remote / "hooks" / "pre-receive"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\necho 'Policy 7: a work item is needed' >&2\nexit 1\n", encoding="utf-8", newline="\n")
        hook.chmod(0o755)
        with self.assertLogs("terrane.app", "WARNING") as logged:
            status, said = self.rename("Uno", "Ada Lovelace")
        self.assertEqual((status, said["saved"]), (503, False))
        self.assertEqual(said["error"], "not saved: git push failed: pre-receive hook declined; "
                                        "Policy 7: a work item is needed")
        self.assertEqual(logged.output, ["WARNING:terrane.app:" + said["error"]])
        self.assertEqual(self.name_of_one(), "One")

    def test_get_latest_that_failed_is_logged_too_and_no_address_is(self) -> None:
        self.remote.rename(self.tmp / "away.git")
        with self.assertLogs("terrane.app", "WARNING") as logged:
            said = self.ask("/api/team/latest", {})[1]
        self.assertEqual(logged.output, ["WARNING:terrane.app:" + said["error"]])
        self.assertNotIn("remote.git", logged.output[0])


class TestWhatATeamServerSays(_TeamServed):
    def test_render_is_off(self) -> None:
        for path in sorted(OFF):
            self.assertEqual(self.ask(path, {}), (409, {"error": "not available on a team server"}), path)
        self.assertFalse((self.team.root / "70_ARTIFACTS").exists())
        self._patch(self.server, "TEAM", None)
        self.assertEqual(self.ask("/api/project/guard", {})[0], 200)

    def test_healthz_answers_without_a_host_or_a_name_and_only_on_a_team_server(self) -> None:
        with mock.patch.object(self.server, "_load_all", side_effect=AssertionError("it read the estate")):
            self.assertEqual(self._get("/healthz", host="10.0.0.7:8020"), (200, b"ok"))
        self._patch(self.server, "TEAM", None)
        self.assertEqual(self._get("/healthz", host="10.0.0.7:8020")[0], 403)
        self.assertEqual(self._get("/healthz")[0], 404)

    def test_the_overview_says_it_is_a_team_server(self) -> None:
        status, said = self.ask("/api/overview")
        self.assertEqual((status, said["team"], said["user"]), (200, True, "Ada Lovelace"))
        self._patch(self.server, "TEAM", None)
        self.assertIs(self.ask("/api/overview")[1]["team"], False)

    def test_an_app_without_a_team_runs_no_git(self) -> None:
        self._patch(self.server, "TEAM", None)
        before = self.on_remote()
        with mock.patch.object(team, "_run", side_effect=AssertionError("it ran git")):
            self.assertEqual(self.rename("Uno")[0], 200)
        self.assertEqual(self.on_remote(), before)
        self.assertEqual(self.team.changed(), [ONE])


class TestADiagramHasAMark(_TeamServed):
    """A diagram is saved whole, from what a page read earlier. What each save
    was read from is said by the file's mark, and one from an older file is
    refused: the last to save used to win, and nobody was told."""

    VIEW = "all-systems"
    PATH = "30_VIEWS/all-systems.view.yaml"
    # Written out over lines, as the app writes one, so that a pin can be added.
    TEXT = ("view_id: all-systems\ntitle: All systems\ncategory: Application\nkind: diagram\n"
            "scope:\n  include:\n    - type: systems\n")
    FILES = dict(_TeamServed.FILES, **{PATH: TEXT})
    ADA, GRACE = "Ada Lovelace", "Grace Hopper"

    def _read(self, view_id: str = VIEW) -> dict:
        status, said = self.ask("/api/view?id=" + view_id)
        self.assertEqual(status, 200, said)
        return said

    def _canvas(self, read: dict, words: str, mark: Any, user: str = ADA) -> Tuple[int, dict]:
        """What the canvas sends: the whole diagram, from what it read."""
        body = {"id": read["id"], "data": dict(read["data"], description=words)}
        if mark is not None:
            body["mark"] = mark
        return self.ask("/api/canvas/save", body, user)

    def _panels(self, read: dict, words: str, **more: Any) -> Dict[str, dict]:
        """The other three saves a page makes from what it read earlier."""
        return {
            "/api/view/compose": dict(more, id=read["id"], data=dict(read["data"], description=words)),
            "/api/view/save": dict(more, id=read["id"], text=read["text"] + "description: %s\n" % words),
            "/api/view/delete": dict(more, id=read["id"]),
        }

    def _on_disk(self) -> str:
        path = self.team.root / self.PATH
        return self.server.view_mark(path)

    def assertMoved(self, status: int, said: dict, now: str) -> None:
        self.assertEqual((status, said), (409, {"error": "someone else changed this diagram", "saved": False,
                                                "moved": True, "mark": now}))

    # ---- the canvas ----------------------------------------------------------

    def test_a_mark_is_the_files_bytes(self) -> None:
        path = self.team.root / self.PATH
        self.assertEqual(self.server.view_mark(path), hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual(self.server.view_mark(self.team.root / "30_VIEWS" / "none.view.yaml"), "")

    def test_a_diagram_is_read_with_its_mark(self) -> None:
        self.assertEqual(self._read()["mark"], self._on_disk())
        self.assertTrue(self._on_disk())
        # Nothing is there yet for a view about to be written.
        self.assertEqual(self.ask("/api/view")[1]["mark"], "")

    def test_a_save_with_the_mark_it_was_read_with_is_saved_and_answers_the_new_mark(self) -> None:
        read = self._read()
        status, said = self._canvas(read, "Ada's", read["mark"])
        self.assertEqual(status, 200, said)
        self.assertNotEqual(said["mark"], read["mark"])
        self.assertEqual(said["mark"], self._on_disk())
        self.assertEqual(self._read()["mark"], said["mark"])
        self.assertEqual(self._canvas(read, "Ada's again", said["mark"])[0], 200)

    def test_a_save_from_an_older_file_is_refused_and_nothing_is_written(self) -> None:
        ada, grace = self._read(), self._read()
        self.assertEqual(self._canvas(ada, "Ada's", ada["mark"])[0], 200)
        before = self.on_remote()
        status, said = self._canvas(grace, "Grace's", grace["mark"], self.GRACE)
        self.assertMoved(status, said, self._on_disk())
        self.assertAsItWas(before)
        self.assertEqual(self.authors(), [self.ADA])
        self.assertEqual(self._read()["data"]["description"], "Ada's")
        self.assertIn("Ada's", git("show", "terrane/working:" + self.PATH, cwd=self.remote))

    def test_keep_mine_with_the_mark_from_the_refusal_is_saved(self) -> None:
        read = self._read()
        self._canvas(read, "Ada's", read["mark"])
        _status, refused = self._canvas(read, "Grace's", read["mark"], self.GRACE)
        status, said = self._canvas(read, "Grace's", refused["mark"], self.GRACE)
        self.assertEqual(status, 200, said)
        self.assertEqual(self._read()["data"]["description"], "Grace's")
        self.assertEqual(self.authors(), [self.GRACE, self.ADA])

    def test_a_save_with_no_mark_is_refused(self) -> None:
        before, read = self.on_remote(), self._read()
        refused = (409, {"error": "reload the page to go on saving", "saved": False})
        self.assertEqual(self._canvas(read, "Ada's", None), refused)
        self.assertEqual(self.ask("/api/canvas/save", {"id": None, "data": {"title": "New", "kind": "diagram"}}), refused)
        for path, body in self._panels(read, "Ada's").items():
            with self.subTest(route=path):
                self.assertEqual(self.ask(path, body), refused)
        self.assertAsItWas(before)

    def test_a_first_save_of_a_new_diagram_sends_an_empty_mark(self) -> None:
        status, said = self.ask("/api/canvas/save", {"id": None, "mark": "", "data": {
            "title": "New one", "category": "Application", "kind": "diagram", "scope": {"pin": ["SYS-ONE"]}}})
        self.assertEqual(status, 200, said)
        self.assertEqual(said["mark"], self._read(said["id"])["mark"])
        # An empty mark says no file is there, and now one is.
        now = said["mark"]
        status, said = self._canvas(self._read(said["id"]), "Over it", "")
        self.assertMoved(status, said, now)

    def test_a_diagram_changed_by_get_latest_refuses_the_older_mark(self) -> None:
        read = self._read()
        self.push(self.colleague("main", "on-main"), self.PATH, _VIEW % (self.VIEW, "By review"))
        self.assertEqual(self.ask("/api/team/latest", {}), (200, {"taken": 1}))
        status, said = self._canvas(read, "Ada's", read["mark"])
        self.assertMoved(status, said, self._on_disk())
        self.assertEqual(self._read()["data"]["title"], "By review")

    def test_keep_mine_writes_a_removed_diagram_again(self) -> None:
        read = self._read()
        status, said = self.ask("/api/view/delete", {"id": self.VIEW, "mark": read["mark"]}, self.GRACE)
        self.assertEqual(status, 200, said)
        status, said = self._canvas(read, "Ada's", read["mark"])
        self.assertMoved(status, said, "")
        self.assertNotIn(self.PATH, self.remote_files())
        status, said = self._canvas(read, "Ada's", said["mark"])
        self.assertEqual(status, 200, said)
        self.assertEqual((said["id"], said["mark"], said["created"]), (self.VIEW, self._on_disk(), True))
        self.assertIn(self.PATH, self.remote_files())
        self.assertEqual(self._read()["data"]["description"], "Ada's")

    # ---- the other ways a diagram's file is written --------------------------

    def test_a_canvas_save_is_not_lost_to_a_panel_opened_before_it(self) -> None:
        for path in ("/api/view/compose", "/api/view/save", "/api/view/delete"):
            with self.subTest(route=path):
                older = self._read()
                self.assertEqual(self._canvas(older, "Ada's, before " + path, older["mark"])[0], 200)
                before = self.on_remote()
                status, said = self.ask(path, self._panels(older, "Grace's", mark=older["mark"])[path], self.GRACE)
                self.assertMoved(status, said, self._on_disk())
                self.assertAsItWas(before)
                self.assertEqual(self._read()["data"]["description"], "Ada's, before " + path)

    def test_a_panel_with_the_mark_it_read_is_saved_and_answers_the_new_one(self) -> None:
        for path in ("/api/view/compose", "/api/view/save", "/api/view/delete"):
            with self.subTest(route=path):
                read = self._read()
                read["text"] = self.TEXT
                status, said = self.ask(path, self._panels(read, "By " + path, mark=read["mark"])[path])
                self.assertEqual(status, 200, said)
                self.assertEqual(said["mark"], self._on_disk())
        self.assertNotIn(self.PATH, self.remote_files())

    def test_a_panel_on_a_removed_diagram_is_told_it_moved(self) -> None:
        read = self._read()
        self.assertEqual(self.ask("/api/view/delete", {"id": self.VIEW, "mark": read["mark"]})[0], 200)
        before = self.on_remote()
        for path, body in self._panels(read, "Grace's", mark=read["mark"]).items():
            with self.subTest(route=path):
                self.assertMoved(*self.ask(path, body, self.GRACE), "")
        self.assertAsItWas(before)

    def test_a_new_view_is_saved_with_an_empty_mark(self) -> None:
        status, said = self.ask("/api/view/save", {"text": _VIEW % ("another", "Another"), "mark": ""})
        self.assertEqual(status, 200, said)
        self.assertEqual(said["mark"], self._read("another")["mark"])

    def test_a_pin_needs_no_mark_and_answers_the_new_one(self) -> None:
        for change in ({"hide": ["SYS-TWO"]}, {"hide": ["SYS-TWO"]}):     # the second changes nothing
            status, said = self.ask("/api/view/membership", dict(change, view=self.VIEW))
            self.assertEqual(status, 200, said)
            self.assertEqual(said["mark"], self._on_disk())

    def test_an_ordinary_app_has_no_mark_and_ignores_one(self) -> None:
        with mock.patch.object(self.server, "TEAM", None):
            read = self._read()
            self.assertNotIn("mark", read)
            for mark in (None, "", "of another file"):
                status, said = self._canvas(read, "Sent with %r" % mark, mark)
                self.assertEqual(status, 200, said)
                self.assertNotIn("mark", said)
            read["text"] = self.TEXT
            for more in ({}, {"mark": "of another file"}):
                bodies = self._panels(read, "Ada's", **more)
                bodies["/api/view/membership"] = dict(more, view=self.VIEW, hide=["SYS-TWO"])
                for path in ("/api/view/compose", "/api/view/save", "/api/view/membership"):
                    status, said = self.ask(path, bodies[path])
                    self.assertEqual(status, 200, said)
                    self.assertNotIn("mark", said)
            status, said = self.ask("/api/view/delete", {"id": self.VIEW, "mark": "of another file"})
            self.assertEqual(status, 200, said)
            self.assertNotIn("mark", said)
            # Gone, it is an unknown view, and an empty mark does not make it again.
            self.assertEqual(self._canvas(read, "Ada's", ""), (404, {"error": "unknown view 'all-systems'"}))


class TestTheTeamsOwnRoutes(_TeamServed):
    """Who and how far ahead, Get latest and Propose."""

    TOKEN = "s3cret-token"

    def setUp(self) -> None:
        super().setUp()
        self._patch(self.server, "_TEAM_LIBRARY", "")

    def by_review(self, path: str, text: str) -> str:
        """`path` arriving on the base branch, as a merged request does."""
        theirs = self.tmp / "on-main"
        return self.push(theirs if theirs.exists() else self.colleague("main", "on-main"), path, text)

    def behind_an_address(self) -> None:
        """The clone's remote under an address with a token in it, which git
        turns into the scratch folder's before it goes anywhere."""
        url = "https://ada:%s@github.com/contoso/estate.git" % self.TOKEN
        git("config", "remote.origin.url", url, cwd=self.team.root)
        git("config", "url.%s.insteadOf" % self.remote.as_posix(), url, cwd=self.team.root)
        self.team = team.Working(self.team.root, team.Settings())
        self._patch(self.server, "TEAM", self.team)

    # ---- who, and how far ahead ----------------------------------------------

    def test_team_says_who_and_how_far_ahead(self) -> None:
        self.rename("Uno")
        self.rename("Eins")
        self.by_review("10_MODEL/systems/SYS-NEW.yaml", _SYSTEM % ("SYS-NEW", "New"))
        self.assertEqual(self.ask("/api/team", user="grace@example.com"),
                         (200, {"user": "grace@example.com", "working": "terrane/working", "base": "main",
                                "ahead": 2, "behind": 1, "unseen": 0}))

    def test_team_says_when_the_working_branch_was_pushed_to_by_hand(self) -> None:
        self.push(self.colleague("terrane/working"), "10_MODEL/systems/SYS-NEW.yaml", _SYSTEM % ("SYS-NEW", "New"))
        self.assertEqual(self.ask("/api/team")[1]["unseen"], 1)
        self.assertEqual(self.ask("/api/team/latest", {}), (200, {"taken": 1}))
        self.assertEqual(self.ask("/api/team")[1]["unseen"], 0)

    def test_team_does_not_fetch_on_every_read(self) -> None:
        with mock.patch.object(self.team, "status", wraps=self.team.status) as fetched:
            first = self.ask("/api/team")
            self.by_review("10_MODEL/systems/SYS-NEW.yaml", _SYSTEM % ("SYS-NEW", "New"))
            self.assertEqual(self.ask("/api/team"), first)
            self.assertEqual(fetched.call_count, 1)
            # The person is not part of what is kept.
            self.assertEqual(self.ask("/api/team", user="Grace")[1]["user"], "Grace")
            with mock.patch.object(self.server, "TEAM_FETCH_SECONDS", 0):
                self.assertEqual(self.ask("/api/team")[1]["behind"], 1)
            self.assertEqual(fetched.call_count, 2)

    def test_team_answers_with_the_remote_away_and_does_not_ask_it_every_time(self) -> None:
        self.rename("Uno")
        self.remote.rename(self.tmp / "away.git")
        with mock.patch.object(self.team, "status", wraps=self.team.status) as fetched, \
                self.assertLogs("terrane.app", "WARNING") as logged:
            for _ in range(2):
                status, said = self.ask("/api/team")
                self.assertEqual((status, said["ahead"], said["behind"]), (200, 1, 0))
        self.assertEqual((fetched.call_count, len(logged.output)), (1, 1))
        self.assertNotIn("remote.git", logged.output[0])

    # ---- Get latest ----------------------------------------------------------

    def test_latest_takes_in_what_the_base_branch_has(self) -> None:
        self.rename("Uno")
        self.assertEqual(self.ask("/api/team")[1]["behind"], 0)
        self.by_review("10_MODEL/systems/SYS-NEW.yaml", _SYSTEM % ("SYS-NEW", "New"))
        self.assertEqual(self.ask("/api/entity?id=SYS-NEW")[0], 404)
        self.assertEqual(self.ask("/api/team/latest", {}), (200, {"taken": 1}))
        self.assertEqual(self.ask("/api/entity?id=SYS-NEW")[1]["record"]["name"], "New")
        self.assertEqual(self.name_of_one(), "Uno")
        self.assertIn("10_MODEL/systems/SYS-NEW.yaml", self.remote_files())
        # The counts are of after it, not the ones kept from before it.
        said = self.ask("/api/team")[1]
        self.assertEqual((said["ahead"], said["behind"]), (2, 0))
        self.assertEqual(self.ask("/api/team/latest", {}), (200, {"taken": 0}))

    def test_latest_names_a_conflicts_files(self) -> None:
        self.rename("Uno")
        before = self.on_remote()
        self.by_review(ONE, _SYSTEM % ("SYS-ONE", "Theirs"))
        status, said = self.ask("/api/team/latest", {})
        self.assertEqual((status, set(said), said["files"]), (409, {"error", "files"}, [ONE]))
        self.assertTrue(said["error"].startswith("not taken in: "), said)
        self.assertAsItWas(before)
        self.assertEqual(self.name_of_one(), "Uno")
        self.assertEqual(self.rename("Eins")[0], 200)

    def test_latest_finishes_a_put_back_first(self) -> None:
        away = self.tmp / "away.git"
        self.remote.rename(away)
        with mock.patch.object(self.team, "_restore", side_effect=team.TeamError("git reset failed: held")), \
                self.assertLogs("terrane.team", "ERROR"):
            self.assertEqual(self.rename("Uno")[0], 503)
        away.rename(self.remote)
        self.by_review("10_MODEL/systems/SYS-NEW.yaml", _SYSTEM % ("SYS-NEW", "New"))
        self.assertEqual(self.ask("/api/team/latest", {}), (200, {"taken": 1}))
        # Ada was told it was not saved, so it does not go out with the merge.
        self.assertEqual(self.name_of_one(), "One")
        self.assertIn("name: One", git("show", "terrane/working:" + ONE, cwd=self.remote))

    def test_latest_that_cannot_reach_the_remote_says_so(self) -> None:
        self.remote.rename(self.tmp / "away.git")
        status, said = self.ask("/api/team/latest", {})
        self.assertEqual((status, set(said)), (503, {"error"}))
        self.assertTrue(said["error"].startswith("not taken in: git fetch failed"), said)
        self.assertNotIn("remote.git", said["error"])

    def test_a_library_that_came_in_from_outside_the_folders_holds_every_save(self) -> None:
        usual = read(self.team.root, CONFIG)
        self.by_review("ours/28_MODULES/README.md", "ours\n")
        self.by_review(CONFIG, usual + "library_paths: [ours]\n")
        status, said = self.ask("/api/team/latest", {})
        self.assertEqual((status, set(said)), (409, {"error"}))
        self.assertIn("library_paths names 'ours'", said["error"])
        before = self.on_remote()
        self.assertEqual(self.rename("Uno"), (409, {"error": said["error"], "saved": False}))
        self.assertAsItWas(before)
        self.assertEqual(self.name_of_one(), "One")
        # Nothing new, and still so.
        self.assertEqual(self.ask("/api/team/latest", {}), (409, said))
        self.by_review(CONFIG, usual)
        self.assertEqual(self.ask("/api/team/latest", {}), (200, {"taken": 1}))
        self.assertEqual(self.rename("Uno")[0], 200)

    def test_a_library_setting_that_does_not_read_says_what_is_wrong(self) -> None:
        usual = read(self.team.root, CONFIG)
        for line, reason in (("library_paths: [gone]\n", "'gone', which is not a folder"),
                             ("library_paths: [\n", "model.yaml")):
            with self.subTest(line=line):
                self.by_review(CONFIG, usual + line)
                status, said = self.ask("/api/team/latest", {})
                self.assertEqual(status, 409, said)
                self.assertIn(reason, said["error"])
                self.assertEqual(self.rename("Uno")[1]["error"], said["error"])

    def test_a_model_file_that_is_not_utf_8_holds_every_save(self) -> None:
        theirs = self.colleague("main", "on-main")
        (theirs / CONFIG).write_bytes(b"name: Caf\xe9\nshipped_library: package\n")
        git("commit", "-qam", "in Latin-1", cwd=theirs)
        git("push", "-q", "origin", "HEAD", cwd=theirs)
        status, said = self.ask("/api/team/latest", {})
        self.assertEqual((status, set(said)), (409, {"error"}), said)
        self.assertIn(CONFIG, said["error"])
        self.assertIn("utf-8", said["error"])
        self.assertEqual(self.rename("Uno"), (409, {"error": said["error"], "saved": False}))

    # ---- Propose -------------------------------------------------------------

    def test_propose_refuses_an_estate_with_errors(self) -> None:
        for number in range(55):
            put(self.team.root, "10_MODEL/systems/SYS-%02d.yaml" % number,
                (_SYSTEM % ("SYS-%02d" % number, "S%02d" % number)).replace("ORG-A", "ORG-GONE"))
        before = self.team.save("Ada", "Fifty-five errors")
        status, said = self.ask("/api/team/propose", {})
        self.assertEqual((status, set(said)), (409, {"error", "errors"}))
        self.assertEqual(said["error"], "the estate has %d errors" % len(self.ask("/api/validate")[1]["errors"]))
        self.assertEqual(len(said["errors"]), 50)
        self.assertIn("ORG-GONE", said["errors"][0])
        self.assertNotIn(str(self.team.root), json.dumps(said))
        self.assertAsItWas(before)

    def test_propose_refuses_a_branch_with_commits_it_has_not_looked_at(self) -> None:
        self.assertEqual(self.rename("Uno")[0], 200)
        self.assertEqual(self.ask("/api/team")[1]["unseen"], 0)
        broken = (_SYSTEM % ("SYS-NEW", "New")).replace("ORG-A", "ORG-GONE")
        theirs = self.push(self.colleague("terrane/working"), "10_MODEL/systems/SYS-NEW.yaml", broken)
        # The estate here is sound; what the request would carry is not.
        self.assertEqual(self.ask("/api/validate")[1]["errors"], [])
        status, said = self.ask("/api/team/propose", {})
        self.assertEqual((status, set(said)), (409, {"error"}), said)
        self.assertTrue(said["error"].startswith("not proposed: "), said)
        self.assertTrue(said["error"].endswith("press Get latest"), said)
        self.assertEqual(self.on_remote(), theirs)
        # Propose fetched, so the page is told without waiting out the minute.
        self.assertEqual(self.ask("/api/team")[1]["unseen"], 1)
        self.assertEqual(self.ask("/api/team/latest", {}), (200, {"taken": 1}))
        status, said = self.ask("/api/team/propose", {})
        self.assertEqual(status, 409)
        self.assertIn("ORG-GONE", said["errors"][0])

    def test_propose_says_why_an_estate_does_not_load(self) -> None:
        put(self.team.root, ONE, "name: [\n")
        self.team.save("Ada", "Broken")
        status, said = self.ask("/api/team/propose", {})
        self.assertEqual((status, said["error"], len(said["errors"])), (409, "the estate has 1 error", 1))
        self.assertIn("SYS-ONE.yaml", said["errors"][0])

    def test_propose_gives_the_changes_and_a_link_without_the_token(self) -> None:
        self.behind_an_address()
        self.assertEqual(self.rename("Uno")[0], 200)
        self.assertEqual(self.ask("/api/delete", {"id": "SYS-TWO"})[0], 200)
        # On the base branch only: nothing of this proposal's.
        self.by_review("10_MODEL/systems/SYS-NEW.yaml", _SYSTEM % ("SYS-NEW", "Newcomer"))
        before = self.on_remote()
        status, said = self.ask("/api/team/propose", {})
        self.assertEqual(status, 200, said)
        picture = said.pop("picture")
        self.assertEqual(said, {
            "working": "terrane/working", "base": "main",
            "changes": [{"path": ONE, "change": "changed"},
                        {"path": "10_MODEL/systems/SYS-TWO.yaml", "change": "removed"}],
            "link": "https://github.com/contoso/estate/compare/main...terrane%2Fworking?expand=1"})
        self.assertTrue(picture.startswith("<svg"), picture[:80])
        self.assertIn("Uno", picture)
        self.assertIn("Two", picture)
        self.assertNotIn("Newcomer", picture)
        self.assertNotIn(self.TOKEN, picture)
        self.assertAsItWas(before)

    def test_propose_draws_the_change_with_no_browser(self) -> None:
        self.assertEqual(self.rename("Uno")[0], 200)
        with mock.patch("terrane.draw.elk.browser_path", return_value=None) as asked:
            said = self.ask("/api/team/propose", {})[1]
        self.assertTrue(asked.called)
        self.assertIn("Uno", said["picture"])

    def test_propose_without_a_picture_still_proposes(self) -> None:
        put(self.team.root, "60_SOURCES/notes.csv", "id\n")
        self.team.save("Ada", "Nothing to draw")
        status, said = self.ask("/api/team/propose", {})
        self.assertEqual((status, said["link"], set(said)), (200, None, {"working", "base", "changes", "link"}))
        self.assertEqual(said["changes"], [{"path": "60_SOURCES/notes.csv", "change": "added"}])
        self.rename("Uno")
        with mock.patch("terrane.diff_picture.changes_between", side_effect=RuntimeError("broke")), \
                mock.patch.object(self.server.traceback, "print_exc") as logged:
            status, said = self.ask("/api/team/propose", {})
        self.assertEqual((status, "picture" in said, logged.called), (200, False, True))

    def test_copies_that_cannot_be_made_lose_the_picture_alone(self) -> None:
        self.rename("Uno")
        for error in (team.TeamError("git archive failed: no space"), OSError("no space left")):
            with self.subTest(error=error), mock.patch.object(self.team, "copies", side_effect=error), \
                    self.assertLogs("terrane.app", "WARNING") as logged:
                status, said = self.ask("/api/team/propose", {})
                self.assertEqual((status, "picture" in said, len(said["changes"])), (200, False, 1), said)
            self.assertIn("no space", logged.output[0])

    def test_a_save_does_not_wait_for_the_picture(self) -> None:
        self.rename("Uno")
        saved = []

        def draw(*_args, **_named):
            saved.append(self.rename("Zwei", "Grace", "SYS-TWO")[0])
            raise RuntimeError("enough")

        with mock.patch("terrane.diff_picture.changes_between", draw), \
                mock.patch.object(self.server.traceback, "print_exc"):
            self.assertEqual(self.ask("/api/team/propose", {})[0], 200)
        self.assertEqual(saved, [200])

    def test_nothing_said_with_the_remote_away_carries_the_address(self) -> None:
        self.behind_an_address()
        self.rename("Uno")
        self.remote.rename(self.tmp / "away.git")
        put(self.team.root, ONE, _SYSTEM % ("SYS-ONE", "Left behind"))
        with self.assertLogs("terrane", "WARNING") as logged:
            said = [self.ask("/api/team"), self.ask("/api/team/latest", {}), self.ask("/api/team/propose", {}),
                    self.rename("Eins")]
        self.assertEqual([status for status, _ in said], [200, 503, 503, 503])
        self.assertTrue(said[2][1]["error"].startswith("not proposed: "), said[2])
        for part in (self.TOKEN, "contoso/estate"):
            self.assertNotIn(part, json.dumps(said) + "".join(logged.output))

    def test_the_three_routes_are_not_there_on_an_ordinary_app(self) -> None:
        self._patch(self.server, "TEAM", None)
        with mock.patch.object(team, "_run", side_effect=AssertionError("it ran git")):
            for path, body in (("/api/team", None), ("/api/team/latest", {}), ("/api/team/propose", {})):
                self.assertEqual(self.ask(path, body), (404, {"error": "no such endpoint"}), path)


class TestTheRoutes(_TeamServed):
    def _bodies(self) -> Dict[str, dict]:
        """A body for each route of `WRITES_NOTHING` that reaches its work."""
        kit = next(m.module_id for m in load_modules(self.team.root).values() if m.is_kit)
        table = _file("systems.csv", "system_id,name,status,criticality,owner_org_id\nSYS-3,Three,Active,Low,ORG-A\n")
        status, upload = self.ask("/api/sources/read", table)
        self.assertEqual(status, 200, upload)
        columns = {c: c for c in ("system_id", "name", "status", "criticality", "owner_org_id")}
        chosen = {"token": upload["token"], "choice": {"kind": "systems", "columns": columns}}
        sketch = _file("sketch.mmd", "flowchart LR\n  a[Three] --> b[Four]\n")
        status, drawing = self.ask("/api/adopt/read", sketch)
        self.assertEqual(status, 200, drawing)
        # The one shipped part that needs neither another part nor a landing zone's own services.
        parts = {"modules": [{"module": "vendor-tenancy", "with": {"vendor": "Acme"}}]}
        status, shape = self.ask("/api/archetype/compose", dict(parts, id="probe"))
        self.assertEqual(status, 200, shape)
        product = {"name": "Probe", "status": "Planned", "owner_org_id": "ORG-A", "criticality": "Medium"}
        parameters = {"slug": "prb", "product_name": "Probe", "owner_org": "ORG-A", "domain": "Probing",
                      "account": "azure-probe-prod"}
        return {
            "/api/archetype/compose": dict(parts, id="probe"),
            "/api/canvas/kit": {"kit": kit},
            "/api/assemble/preview": {"id": "PRD-PROBE", "values": product, "compose": parts, "parameters": parameters},
            "/api/sketch/view": {"ids": ["SYS-ONE", "SYS-TWO"]},
            "/api/sketch/module": {"ids": ["SYS-ONE", "SYS-TWO"]},
            "/api/sources/read": table,
            "/api/sources/words": chosen,
            "/api/sources/preview": chosen,
            "/api/adopt/read": sketch,
            "/api/regroup/options": {"id": "SYS-ONE", "into": [{"field": "network_zone", "value": "DMZ"}]},
            "/api/view/preview": {"text": _VIEW % ("probe", "Probe")},
            "/api/archetype/preview": {"text": shape["text"]},
            "/api/block/preview": {"block": "public-web-tier", "name": "Probe"},
            "/api/team/propose": {},
            # Last, for the two uploads above to be there until now.
            "/api/sources/discard": {"token": upload["token"]},
            "/api/adopt/discard": {"token": drawing["token"]},
        }

    def test_every_post_route_is_placed(self) -> None:
        posted = {path for method, path in self.server.ROUTES if method == "POST"}
        for path in sorted(posted):
            holding = [name for name, paths in PLACES.items() if path in paths]
            self.assertEqual(len(holding), 1, "%s is in %s; decide what a team server does with it"
                             % (path, holding or "none of the sets"))
        self.assertEqual(set().union(*PLACES.values()), posted)
        self.assertEqual(OFF, self.server.TEAM_OFF)

        before = self.on_remote()
        bodies = self._bodies()
        self.assertEqual(set(bodies), WRITES_NOTHING)
        for path, body in bodies.items():
            with self.subTest(route=path):
                # Without the team, so that nothing puts back what it wrote;
                # Propose is only there with one, and puts nothing back.
                with mock.patch.object(self.server, "TEAM", self.team if path == "/api/team/propose" else None):
                    status, said = self.ask(path, body)
                self.assertEqual(status, 200, said)
                self.assertEqual(self.team.changed(), [])
                self.assertAsItWas(before)

    def test_every_committed_route_takes_the_write_lock(self) -> None:
        def locks(function: Any) -> bool:
            return "with _LOCK" in inspect.getsource(function)

        without = []
        for path in sorted(COMMITTED):
            route = self.server.ROUTES[("POST", path)]
            named = set(re.findall(r"\b(\w+)\(", inspect.getsource(route)))
            helpers = [helper for helper in (getattr(self.server, name, None) for name in sorted(named))
                       if inspect.isfunction(helper) and helper.__module__ == self.server.__name__]
            if not (locks(route) or any(locks(helper) for helper in helpers)):
                without.append(path)
        self.assertEqual(without, [], "these write without the write lock")


class TestStartingOne(_TeamServed):
    """What `main` makes of the two options."""

    TEAMED = ("--pinned", "--user-header", HEADER, "--team-working", "terrane/working")

    def _main(self, *args: str) -> Tuple[int, str, Any]:
        """The exit code, what was printed, and the `TEAM` it served with."""
        served = []

        class Stopped:
            def __init__(self, *_args) -> None:
                pass

            def serve_forever(self) -> None:
                served.append(True)
                raise KeyboardInterrupt

            def server_close(self) -> None:
                pass

        out = io.StringIO()
        # `main` sets these; each patch puts back what was there.
        with mock.patch.multiple(self.server, Server=Stopped, TEAM=None, PINNED=False, USER_HEADER="", DRAFTS=None,
                                 READ_ONLY=False), \
                redirect_stdout(out), redirect_stderr(out):
            code = self.server.main(["--root", str(self.team.root), *args])
            self.assertEqual(bool(served), code == 0, out.getvalue())
            return code, out.getvalue(), self.server.TEAM

    def _library(self, line: str, folder: str) -> None:
        put(self.team.root, CONFIG, "name: Contoso\n" + line)
        put(self.team.root, folder + "/28_MODULES/README.md", "ours\n")

    def test_main_refuses_a_team_server_that_is_not_pinned_or_has_no_header(self) -> None:
        for args in (["--team-base", "main"], ["--team-working", "w"], ["--team-base", "main", "--pinned"]):
            code, said, _ = self._main(*args)
            self.assertEqual(code, 2, args)
            self.assertIn("--team-", said)
            self.assertIn("--user-header", said)

    def test_main_refuses_a_branch_with_no_name(self) -> None:
        for option in ("--team-base", "--team-working"):
            code, said, _ = self._main("--pinned", "--user-header", HEADER, option, " ")
            self.assertEqual(code, 2, option)
            self.assertIn("branch", said)

    def test_main_refuses_the_base_branch_as_the_working_one(self) -> None:
        code, said, served = self._main(*self.TEAMED, "--team-base", "terrane/working")
        self.assertEqual((code, served), (1, None))
        self.assertIn("review", said)

    def test_main_refuses_a_clone_with_a_commit_that_was_never_sent(self) -> None:
        put(self.team.root, ONE, _SYSTEM % ("SYS-ONE", "Uno"))
        git("commit", "-qam", "never sent", cwd=self.team.root)
        code, said, served = self._main(*self.TEAMED)
        self.assertEqual((code, served), (1, None))
        self.assertIn("clone it afresh", said)

    def test_main_refuses_a_clone_with_changes_that_were_never_committed(self) -> None:
        for path in (ONE, "README.md"):
            with self.subTest(path=path):
                put(self.team.root, path, _SYSTEM % ("SYS-ONE", "At work"))
                code, said, served = self._main(*self.TEAMED)
                self.assertEqual((code, served), (1, None))
                self.assertIn("never committed; clone it afresh", said)
                self.assertIn("At work", read(self.team.root, path))
                (self.team.root / path).unlink()
                if path == ONE:
                    git("checkout", "-q", "--", ONE, cwd=self.team.root)
        self.assertEqual(self._main("--pinned", "--user-header", HEADER)[0], 0)

    def test_main_says_which_names_it_answers_on(self) -> None:
        with mock.patch.object(self.server, "ALLOWED_HOSTS", set(self.server.ALLOWED_HOSTS)):
            code, said, _ = self._main(*self.TEAMED, "--host", "0.0.0.0", "--allow-host", "App.example.org")
            self.assertEqual(code, 0, said)
            self.assertIn("answers on 127.0.0.1, localhost, ::1, app.example.org;", said)
            self.assertNotIn("TERRANE_ALLOW_HOST", said)
            # Left out, every request a person makes is refused, and the
            # server looked well.
            said = self._main(*self.TEAMED, "--host", "0.0.0.0")[1]
            self.assertIn("answers on 127.0.0.1, localhost, ::1;", said)
            self.assertIn("TERRANE_ALLOW_HOST", said)

    def test_main_refuses_drafts_on_a_team_server(self) -> None:
        code, said, _ = self._main(*self.TEAMED, "--drafts", str(self.tmp / "drafts"))
        self.assertEqual(code, 2)
        self.assertIn("--drafts", said)

    def test_main_refuses_a_read_only_catalog_on_a_team_server(self) -> None:
        # Taken together, they made a server whose bar offered Get latest and
        # Propose, and which refused both and every save.
        code, said, _ = self._main(*self.TEAMED, "--catalog-read-only")
        self.assertEqual(code, 2, said)
        self.assertIn("--catalog-read-only", said)
        self.assertEqual(self._main("--pinned", "--user-header", HEADER, "--catalog-read-only")[0], 0)

    def test_main_serves_a_team_and_only_when_asked(self) -> None:
        code, _, served = self._main(*self.TEAMED)
        self.assertEqual(code, 0)
        self.assertEqual((served.root, served.settings), (self.team.root.resolve(), team.Settings()))
        self.assertIsNone(self._main("--pinned", "--user-header", HEADER)[2])

    def test_main_refuses_a_folder_that_is_not_the_clone_on_the_working_branch(self) -> None:
        git("checkout", "-q", "main", cwd=self.team.root)
        code, said, served = self._main(*self.TEAMED)
        self.assertEqual((code, served), (1, None))
        self.assertIn("main, not terrane/working", said)
        self.assertEqual(self._main("--pinned", "--user-header", HEADER)[0], 0)
        git("checkout", "-q", "terrane/working", cwd=self.team.root)
        below = self.team.root / "below"
        for path in (CONFIG, UNIT):
            put(below, path, read(self.team.root, path))
        code, said, _ = self._main(*self.TEAMED, "--root", str(below))
        self.assertEqual(code, 1)
        self.assertIn("top", said)

    def test_main_refuses_a_library_outside_the_folders_it_commits(self) -> None:
        self._library("shipped_library: package\nlibrary_paths: [ours]\n", "ours")
        code, said, _ = self._main(*self.TEAMED)
        self.assertEqual(code, 1)
        self.assertIn("ours", said)
        self.assertIn("10_MODEL, 30_VIEWS, 60_SOURCES, library", said)
        self.assertEqual(self._main("--pinned", "--user-header", HEADER)[0], 0)

    def test_main_refuses_a_library_at_the_top_of_the_estate(self) -> None:
        # With no `shipped_library` the estate's top is its library, and a
        # shape is saved into `20_ARCHETYPES/` there.
        self._library("", ".")
        code, said, _ = self._main(*self.TEAMED)
        self.assertEqual(code, 1)
        self.assertIn("shipped_library", said)

    def test_main_starts_with_the_library_in_its_usual_folder(self) -> None:
        self._library("shipped_library: package\nlibrary_paths: [library]\n", "library")
        self.team.save("Ada", "A library")
        self.assertEqual(self._main(*self.TEAMED)[0], 0)


if __name__ == "__main__":
    unittest.main()
