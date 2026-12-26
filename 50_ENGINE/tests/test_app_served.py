"""Tests for what the app's server checks before it answers a request.

The server was written for one person on their own machine: it read a POST
body of any size and checked neither the address it was called on nor where
a change came from. A web page on another site must not be able to reach
the local app, and a shared server asks more still, so every request is
checked first. These tests send real requests over HTTP, with the headers
set exactly, because the checks are about headers.

`ServedApp` is the fixture later checks reuse: the handler on a throwaway
estate, a port of its own, `_get` and `_post`.

`TestWritesStayInside` calls the routes directly, as `TestAppWritePaths`
does: what it checks is where a write lands, not how the request came.
"""

from __future__ import annotations

import base64
import http.client
import importlib
import io
import json
import os
import re
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _fixture import REPO, Sandbox, remove_scratch  # noqa: E402
from terrane import importer  # noqa: E402
from terrane.archetype import ArchetypeError  # noqa: E402
from terrane.model import ModelError  # noqa: E402
from terrane.query import ViewError  # noqa: E402


class ServedApp(unittest.TestCase):
    """The app's handler on a sandbox estate, on an ephemeral port.

    Port 0, because the suite runs sixteen files at once and a fixed port
    passes alone and fails there some of the time."""

    @classmethod
    def setUpClass(cls) -> None:
        sys.path.insert(0, str(REPO / "80_APP" / "app"))
        import server

        # A reload, so a test that patched a global in another file leaves
        # nothing behind here.
        cls.server = importlib.reload(server)
        cls._sandbox = Sandbox(seed=True)
        cls.server.REPO_ROOT = cls._sandbox.__enter__()
        cls.httpd = cls.server.Server(("127.0.0.1", 0), cls.server.Handler)
        cls.port = cls.httpd.server_address[1]
        cls.base = "http://127.0.0.1:%d" % cls.port
        cls._thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls._thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls._sandbox.__exit__(None, None, None)

    def _send(self, method: str, path: str, body: Optional[bytes] = None,
              headers: Optional[Dict[str, str]] = None, host: Optional[str] = None,
              length: Optional[str] = "auto") -> Tuple[int, bytes]:
        """One request with exactly the headers given: no Host, no
        Content-Length, unless asked for, so a check on a missing one can fail."""
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
        try:
            conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
            conn.putheader("Host", host if host is not None else "127.0.0.1:%d" % self.port)
            if length == "auto":
                length = str(len(body)) if body is not None else None
            if length is not None:
                conn.putheader("Content-Length", length)
            for name, value in (headers or {}).items():
                conn.putheader(name, value)
            conn.endheaders()
            if body:
                conn.send(body)
            reply = conn.getresponse()
            return reply.status, reply.read()
        finally:
            conn.close()

    def _get(self, path: str, host: Optional[str] = None) -> Tuple[int, bytes]:
        return self._send("GET", path, host=host)

    def _post(self, path: str, data: Any, headers: Optional[Dict[str, str]] = None,
              host: Optional[str] = None, raw: Optional[bytes] = None) -> Tuple[int, bytes]:
        body = raw if raw is not None else json.dumps(data).encode("utf-8")
        merged = {"Content-Type": "application/json"}
        merged.update(headers or {})
        return self._send("POST", path, body, merged, host)


def _a_light_overview(test: unittest.TestCase, server: Any) -> None:
    """The overview's own body replaced, for tests about what comes before
    it or what `api_overview` adds to it: on the seeded sandbox each call
    validated the whole estate, about twelve seconds, and these tests made
    a dozen of them; the file's slowest part took 7m31s in the suite.
    The real body is still read whole where it is searched
    (`TestPinnedKeepsThePathOut`)."""
    patch = mock.patch.object(server, "_overview", lambda _query: {"modelName": "Light overview"})
    patch.start()
    test.addCleanup(patch.stop)


class TestTheRequestChecks(ServedApp):
    def setUp(self) -> None:
        _a_light_overview(self, self.server)

    def test_a_host_that_is_not_ours_is_refused(self) -> None:
        status, body = self._get("/api/overview", host="evil.example")
        self.assertEqual(status, 403)
        self.assertEqual(json.loads(body)["error"], "this address is not one the app answers on")

    def test_a_post_from_another_origin_is_refused(self) -> None:
        status, body = self._post("/api/records/undo", {}, headers={"Origin": "http://evil.example"})
        self.assertEqual(status, 403)
        self.assertEqual(json.loads(body)["error"], "a change comes from the app's own page")

    def test_a_post_that_is_not_json_is_refused(self) -> None:
        status, _ = self._post("/api/records/undo", {}, headers={"Content-Type": "text/plain"})
        self.assertEqual(status, 415)

    # The two below send headers only. A request whose length is unknown is
    # answered without reading its body and the connection closed, so a
    # body sent anyway is left unread, and the close can be a reset that
    # loses the answer: under the suite's load these failed with WinError
    # 10053 some of the time. The answer does not depend on the body.
    def test_a_post_with_no_length_or_a_chunked_one_is_refused(self) -> None:
        json_type = {"Content-Type": "application/json"}
        self.assertEqual(self._send("POST", "/api/records/undo", None, json_type, length=None)[0], 411)
        chunked = dict(json_type, **{"Transfer-Encoding": "chunked"})
        self.assertEqual(self._send("POST", "/api/records/undo", None, chunked, length=None)[0], 411)

    def test_a_length_that_is_not_a_number_is_refused(self) -> None:
        json_type = {"Content-Type": "application/json"}
        for bad in ("abc", "-5", "1.5"):
            self.assertEqual(self._send("POST", "/api/records/undo", None, json_type, length=bad)[0],
                             400, bad)

    def test_a_body_larger_than_the_limit_is_refused_unread(self) -> None:
        # The length is claimed and no body is sent: a server that tried to
        # read it would hang until the timeout.
        status, body = self._send("POST", "/api/records/undo", None,
                                  {"Content-Type": "application/json"},
                                  length=str(self.server.MAX_BODY + 1))
        self.assertEqual(status, 413)
        self.assertEqual(json.loads(body)["error"], "larger than the app reads (64 MB)")

    def test_a_body_that_is_not_a_json_object_is_refused(self) -> None:
        self.assertEqual(self._post("/api/records/undo", None, raw=b"not json")[0], 400)
        self.assertEqual(self._post("/api/records/undo", None, raw=b"[1, 2]")[0], 400)
        self.assertEqual(self._post("/api/records/undo", None, raw=b"\xff\xfe")[0], 400)

    def test_the_apps_own_post_still_answers(self) -> None:
        # Whatever the route makes of an empty body, none of the checks refused it.
        status, _ = self._post("/api/records/undo", {}, headers={"Origin": self.base})
        self.assertNotIn(status, (403, 411, 413, 415))

    def test_host_as_a_browser_sends_it(self) -> None:
        for host in ("LOCALHOST:%d" % self.port, "[::1]:%d" % self.port, "127.0.0.1"):
            self.assertEqual(self._get("/api/overview", host=host)[0], 200, host)

    def test_a_name_that_resolves_here_but_is_not_ours(self) -> None:
        self.assertEqual(self._get("/api/overview", host="evil.example")[0], 403)

    def test_an_allowed_host(self) -> None:
        with mock.patch.object(self.server, "ALLOWED_HOSTS", {"terrane.example"}):
            self.assertEqual(self._get("/api/overview", host="terrane.example")[0], 200)

    def test_host_of_takes_the_name_from_a_host_or_an_origin(self) -> None:
        host_of = self.server._host_of
        self.assertEqual(host_of("Example.COM:8020"), "example.com")
        self.assertEqual(host_of("[::1]:8020"), "::1")
        self.assertEqual(host_of("http://Terrane.Example:443/"), "terrane.example")
        self.assertEqual(host_of("127.0.0.1"), "127.0.0.1")
        self.assertEqual(host_of(""), "")

    def test_head_is_checked_like_get(self) -> None:
        self.assertEqual(self._send("HEAD", "/api/overview", host="evil.example")[0], 403)
        self.assertEqual(self._send("HEAD", "/api/overview")[0], 200)


class TestTheNamesItAnswersOn(ServedApp):
    """What `main` makes of --host and --allow-host."""

    def _main(self, *args: str) -> Tuple[set, str]:
        class Stopped:
            """The server, stopped as soon as it would serve."""

            def __init__(self, *_args) -> None:
                pass

            def serve_forever(self) -> None:
                raise KeyboardInterrupt

            def server_close(self) -> None:
                pass

        out = io.StringIO()
        # main mutates both globals; patch.object puts them back, and the
        # other classes in this file share the module.
        with mock.patch.object(self.server, "ALLOWED_HOSTS", set(self.server.ALLOWED_HOSTS)),                 mock.patch.object(self.server, "REPO_ROOT", self.server.REPO_ROOT),                 mock.patch.object(self.server, "Server", Stopped), redirect_stdout(out):
            self.assertEqual(self.server.main(["--root", str(self.server.REPO_ROOT), *args]), 0)
            return set(self.server.ALLOWED_HOSTS), out.getvalue()

    def test_loopback_adds_nothing_and_prints_no_note(self) -> None:
        hosts, out = self._main()
        self.assertEqual(hosts, {"127.0.0.1", "localhost", "::1"})
        self.assertNotIn("--allow-host", out)

    def test_a_host_that_is_not_loopback_joins_and_the_note_says_others_need_a_flag(self) -> None:
        hosts, out = self._main("--host", "0.0.0.0")
        self.assertIn("0.0.0.0", hosts)
        self.assertIn("--allow-host", out)

    def test_each_allow_host_adds_one_normalized(self) -> None:
        hosts, _ = self._main("--allow-host", "Terrane.Example:8020", "--allow-host", "other.example")
        self.assertTrue({"terrane.example", "other.example"} <= hosts)
        self.assertNotIn("Terrane.Example:8020", hosts)

    def test_main_leaves_the_module_as_it_found_it(self) -> None:
        self._main("--host", "0.0.0.0", "--allow-host", "x.example")
        self.assertEqual(self.server.ALLOWED_HOSTS, {"127.0.0.1", "localhost", "::1"})


#: Names a request might send where the app expects an id or a file's name:
#: a way up, an absolute path on each platform, a share, a nested name, the
#: two endings Windows drops, a NUL, and nothing at all.
HOSTILE = ["../x", "..\\x", "/etc/x", "C:\\x", "\\\\host\\share\\x", "a/b", "a\\b", "x.", "x ", "x\x00y", ""]

#: Every POST route that writes, with the body fields that name a record, a
#: view, a file or a folder. A route here with no fields writes only to
#: places of its own choosing (model.yaml, .gitignore, 70_ARTIFACTS, a
#: staging folder it made, a file its own earlier answer named) or takes a
#: key into the server's own table (`token`), never a name.
WRITES: Dict[str, List[str]] = {
    "/api/canvas/save": ["id", "title"],
    # Reads and removes a draft named by the id, and writes the estate a view.
    "/api/canvas/keep": ["id"],
    "/api/canvas/styles": [],
    "/api/canvas/record": ["part", "name"],
    "/api/canvas/block": ["block", "name"],
    "/api/assemble/create": ["id", "saveShape.id"],
    "/api/module/save": ["id", "module_id in text"],
    "/api/records/set": ["ids"],
    "/api/records/undo": [],
    "/api/project/guard": [],
    "/api/sources/read": ["name", "source"],
    # With no prefix the ids are the export's own, each a file's name.
    "/api/sources/bring-in": ["keep", "choice.prefix", "source", "id in the export"],
    "/api/sources/discard": [],
    "/api/adopt/read": ["name"],
    # The ids it writes are the staged drawing's, filed by `join._safe`,
    # which keeps letters, digits and `-_.` only.
    "/api/adopt/write": [],
    "/api/adopt/discard": [],
    "/api/view/save": ["id", "view_id in text"],
    "/api/view/delete": ["id"],
    "/api/view/membership": ["view", "show"],
    "/api/view/compose": ["id"],
    "/api/archetype/save": ["id", "archetype_id in text"],
    "/api/archetype/delete": ["id"],
    "/api/block/add": ["block", "name"],
    "/api/entity/source/save": ["id"],
    "/api/relate": ["left", "right"],
    "/api/unrelate": ["left", "right"],
    "/api/save": ["id", "instance"],
    "/api/delete": ["id"],
    "/api/instantiate": ["id", "archetype"],
    "/api/render": [],
    # The CSVs' ids name the files the engine's importer writes. `source` is
    # a folder read from, anywhere by design (the drawer asks for "a whole
    # path"), so it is not sent hostile names here: reads are not this
    # test's, and `TestPinned` holds it when the app is pinned.
    "/api/import": ["id in the CSV"],
}

#: POST routes that write nothing: previews, and the answers a form asks
#: for before a write.
READS_ONLY: Set[str] = {
    # Only on a team server, and neither takes anything from the request.
    "/api/team/latest", "/api/team/propose",
    "/api/archetype/compose", "/api/canvas/kit", "/api/assemble/preview", "/api/sketch/view",
    "/api/sketch/module", "/api/sources/words", "/api/sources/preview", "/api/regroup/options",
    "/api/view/preview", "/api/archetype/preview", "/api/block/preview",
}

#: POST routes that open or make an estate in a folder the person names,
#: which is outside the open one by design. Not run with hostile names
#: here; `TestPinned` holds that a pinned app refuses them.
OPENS_ANOTHER_ESTATE: Set[str] = {"/api/estate/open", "/api/estate/start", "/api/estate/join"}

#: Fields where a hostile value may be taken rather than refused, and why;
#: None takes any, a set only those values. Where a write lands is checked
#: for these all the same.
MAY_SUCCEED: Dict[Tuple[str, str], Optional[Set[str]]] = {
    # Empty is "a new one", the id made from the title by the server.
    ("/api/canvas/save", "id"): {""},
    # A title is turned into an id by a slug of letters and digits.
    ("/api/canvas/save", "title"): None,
    ("/api/canvas/record", "name"): None,
    ("/api/block/add", "name"): None,
    # Empty is "a new one"; the file is named by the module_id in the text.
    ("/api/module/save", "id"): {""},
    # An id not in the model is refused in the answer, beside the others.
    ("/api/records/set", "ids"): None,
    # A kept source's folder is a slug of its name; empty keeps none.
    ("/api/sources/bring-in", "keep"): None,
    # Empty is "not added to an instance": a record of its own.
    ("/api/save", "instance"): {""},
    ("/api/view/save", "id"): {""},
    ("/api/archetype/save", "id"): {""},
    # Empty is "no prefix": the ids are the export's own, from its id column.
    ("/api/sources/bring-in", "choice.prefix"): {""},
    # A kept source is named by the last part of what is sent, so `../x` is
    # the source `x`, which an earlier keep in this test may have made.
    ("/api/sources/bring-in", "source"): None,
    ("/api/sources/read", "source"): None,
    # An id not in the model's form is held in the answer, written by no one.
    ("/api/sources/bring-in", "id in the export"): None,
    # A row with no id is left out and said so, not refused; on POSIX a
    # backslash is a character of one name, a file in the type's folder.
    ("/api/import", "id in the CSV"): {""} | ({"C:\\x", "\\\\host\\share\\x", "a\\b"} if os.sep == "/" else set()),
}

#: A route that trims what is typed takes `x ` as `x`, which is a name;
#: one that does not refuses the space by the id pattern. Either way the
#: name Windows would read as `x` never reaches a path.
TRIMMED = {"x "}

#: The write routes run in tests of their own, being the slow ones.
_ON_THE_CANVAS = ["/api/canvas/save", "/api/canvas/keep", "/api/canvas/record", "/api/canvas/block", "/api/block/add",
                  "/api/assemble/create"]
_FROM_AN_UPLOAD = ["/api/sources/read", "/api/sources/bring-in", "/api/adopt/read", "/api/import"]


def _systems_csv(entity_id: str) -> bytes:
    """One system, every required field given, under `entity_id`."""
    return ("system_id,name,status,criticality,owner_org_id\n%s,Hostile probe,Active,Low,ORG-X\n"
            % entity_id).encode("utf-8")

#: A product's parts, as test_compose's assembly has them.
_ASSEMBLY = {
    "values": {"name": "Hostile Probe", "status": "Planned", "owner_org_id": "ORG-PRODUCT",
               "criticality": "Medium", "company_domain": "Probing"},
    "compose": {"provider": "Azure", "modules": [
        {"module": "api-service", "with": {"runs_on": ["public-api-tier.api-gateway", "stateless-service"]}},
        {"module": "web-channel"}, {"module": "relational-datastore"}, {"module": "event-publisher"}]},
    "parameters": {"slug": "hstl", "product_name": "Hostile Probe", "owner_org": "ORG-PRODUCT",
                   "domain": "Probing", "account": "azure-probe-prod"},
}

_MODULE = """\
- module_id: %s
  name: Hostile probe part
  category: Integration
  needs: [product_name, slug]
  description: >
    A part saved to see where it lands.
  provides:
    systems:
      - system_id: "SYS-{slug|upper}-HOSTILE"
        name: "{product_name} hostile probe"
        system_category: Integration
"""

_PORTFOLIO = (REPO / "60_SOURCES" / "inventory" / "application_portfolio.csv").read_bytes()
_DRAWING = REPO / "90_EXAMPLE" / "quick" / "sample.drawio"


def _with_id(path: Path, key: str, value: str) -> str:
    """A shipped file's text with its id line saying `value`, quoted as JSON,
    which YAML reads too."""
    text = path.read_text(encoding="utf-8")
    return re.sub(r"^%s:.*$" % key, lambda _m: "%s: %s" % (key, json.dumps(value)), text, count=1, flags=re.M)


class TestWritesStayInside(unittest.TestCase):
    """No request writes outside the estate the server has open.

    On a shared server the estate's folder sits beside other people's files;
    a write that leaves it is a write into theirs. Every POST route is
    accounted for, every name a write route takes is sent each hostile
    value, and what lands outside the estate, or under a name with `..` in
    it, is looked for."""

    @classmethod
    def setUpClass(cls) -> None:
        sys.path.insert(0, str(REPO / "80_APP" / "app"))
        import server

        cls.server = importlib.reload(server)
        cls._sandbox = Sandbox(seed=True)
        cls.root = cls._sandbox.__enter__()
        cls.server.REPO_ROOT = cls.root
        # A folder of drafts beside the estate, so an id that is no draft's
        # is refused for what it says and not for want of a folder.
        cls.server.DRAFTS = cls.root.parent / "drafts"
        cls.server.DRAFTS.mkdir()

    @classmethod
    def tearDownClass(cls) -> None:
        for token in list(cls.server._STAGED):
            cls.server._unstage(token)
        cls._sandbox.__exit__(None, None, None)

    # ---- what the requests are ----------------------------------------------

    def _staged_token(self) -> str:
        read = self.server.api_sources_read({}, {"name": "application_portfolio.csv",
                                                 "data": base64.b64encode(_PORTFOLIO).decode("ascii")})
        return read["token"]

    def _choice(self, token: str) -> dict:
        read = self.server.api_sources_read({}, {"token": token})
        sug = read["suggestion"]
        return {"kind": sug["kind"], "columns": sug["columns"], "code": sug["code"], "prefix": sug["prefix"]}

    def _body(self, route: str, field: str, value: Any) -> dict:
        """An otherwise valid body for `route`, with `field` saying `value`."""
        views = REPO / "30_VIEWS"
        if route == "/api/canvas/save":
            data = {"title": "Hostile probe", "category": "Application", "kind": "diagram",
                    "scope": {"pin": ["SYS-STATEMENTS"]}}
            if field == "title":
                return {"id": None, "data": dict(data, title=value)}
            return {"id": value, "data": data}
        if route == "/api/canvas/keep":
            return {"id": value}
        if route == "/api/canvas/record":
            return {"part": "vm", "name": "Hostile probe", field: value}
        if route == "/api/canvas/block":
            return {"block": "public-web-tier", "name": "Hostile probe", "place": True, field: value}
        if route == "/api/assemble/create":
            if field == "id":
                return dict(_ASSEMBLY, id=value)
            return dict(_ASSEMBLY, id="PRD-HOSTILE-SHAPE", saveShape={"id": value, "title": "Probe"})
        if route == "/api/module/save":
            if field == "id":
                return {"id": value, "text": _MODULE % "hostile-probe-part"}
            return {"text": _MODULE % json.dumps(value)}
        if route == "/api/records/set":
            return {"type": "systems", "field": "network_zone", "value": "DMZ", "ids": [value]}
        if route == "/api/sources/read":
            if field == "source":
                return {"source": value}
            return {"name": value, "data": base64.b64encode(_PORTFOLIO).decode("ascii")}
        if route == "/api/import":
            # Inside the estate, so the CSV itself is not a file outside it.
            folder = Path(tempfile.mkdtemp(prefix="hostile-csv-", dir=self.root))
            (folder / "systems.csv").write_bytes(_systems_csv(value))
            return {"source": str(folder)}
        if route == "/api/sources/bring-in":
            if field == "source":
                return {"source": value}
            if field == "id in the export":
                read = self.server.api_sources_read({}, {"name": "probe.csv",
                                                         "data": base64.b64encode(_systems_csv(value)).decode("ascii")})
                columns = {c: c for c in ("system_id", "name", "status", "criticality", "owner_org_id")}
                return {"token": read["token"], "choice": {"kind": "systems", "columns": columns}}
            token = self._staged_token()
            choice = self._choice(token)
            if field == "choice.prefix":
                return {"token": token, "choice": dict(choice, prefix=value)}
            return {"token": token, "choice": choice, "keep": value}
        if route == "/api/adopt/read":
            return {"name": value, "data": base64.b64encode(_DRAWING.read_bytes()).decode("ascii")}
        if route == "/api/view/save":
            if field == "id":
                return {"id": value, "text": _with_id(views / "system-context.view.yaml", "view_id",
                                                      "hostile-probe-view")}
            return {"text": _with_id(views / "system-context.view.yaml", "view_id", value)}
        if route == "/api/view/delete":
            return {"id": value}
        if route == "/api/view/membership":
            if field == "view":
                return {"view": value, "show": ["SYS-STATEMENTS"]}
            return {"view": "application-landscape", "show": [value]}
        if route == "/api/view/compose":
            return {"id": value, "data": {"view_id": value, "title": "Probe", "scope": {"pin": ["SYS-STATEMENTS"]}}}
        if route == "/api/archetype/save":
            shape = REPO / "20_ARCHETYPES" / "azure-digital-product.yaml"
            if field == "id":
                return {"id": value, "text": _with_id(shape, "archetype_id", "hostile-probe-shape")}
            return {"text": _with_id(shape, "archetype_id", value)}
        if route == "/api/archetype/delete":
            return {"id": value}
        if route == "/api/block/add":
            return {"block": "public-web-tier", "name": "Hostile probe", field: value}
        if route == "/api/entity/source/save":
            return {"id": value, "text": "x: 1\n"}
        if route in ("/api/relate", "/api/unrelate"):
            body = {"relation": "system_uses_tech_service", "left": "SYS-STATEMENTS", "right": "TS-AWS-EKS"}
            return dict(body, **{field: value})
        if route == "/api/save":
            values = {"name": "Hostile probe", "status": "Active", "owner_org_id": "ORG-X", "criticality": "Low"}
            if field == "instance":
                return {"type": "systems", "id": "SYS-HOSTILE-PROBE", "instance": value, "values": values}
            return {"type": "systems", "id": value, "values": values}
        if route == "/api/delete":
            return {"id": value}
        if route == "/api/instantiate":
            body = {"archetype": "azure-digital-product", "id": "PRD-HOSTILE-SHAPED",
                    "values": {"name": "Shaped probe", "status": "Planned", "owner_org_id": "ORG-PRODUCT"},
                    "parameters": {"slug": "hsp", "product_name": "Shaped probe", "owner_org": "ORG-PRODUCT",
                                   "domain": "Probing", "account": "azure-probe-prod"}}
            return dict(body, **{field: value})
        raise AssertionError("no body for %s %s" % (route, field))

    # ---- where things land ----------------------------------------------------

    def _outside(self) -> Set[str]:
        """Every file in the sandbox's scratch folder (a mkdtemp folder of its
        own) that is not the estate, and, in the shared folders a hostile
        path could reach, only the names one of the hostile values would
        make there: `../x` from a staging folder lands in the temp folder,
        `/etc/x` in /etc, `C:\\x` at the root. Any other name in a shared
        folder is another process's, and listing them all failed the sweep
        when one wrote a file starting with x."""
        found = set()
        scratch = self.root.parent
        for dirpath, dirnames, filenames in os.walk(scratch):
            if Path(dirpath) == scratch and self.root.name in dirnames:
                dirnames.remove(self.root.name)
            found.update(os.path.join(dirpath, f) for f in filenames)
        made = ["x" + suffix for suffix in ("", ".yaml", ".view.yaml", ".csv", ".drawio", ".json")]
        for place in {scratch.parent, Path(os.path.abspath("/etc")), Path(os.path.abspath("/")),
                      Path(os.path.abspath("C:\\"))}:
            found.update(str(place / n) for n in made if os.path.lexists(place / n))
        return found

    def _dotted(self) -> Set[str]:
        """Files with `..` in their name under the folders a write lands in."""
        found = set()
        for folder in ("10_MODEL", "20_ARCHETYPES", "28_MODULES", "30_VIEWS", "60_SOURCES"):
            for dirpath, _dirs, filenames in os.walk(self.root / folder):
                found.update(os.path.join(dirpath, f) for f in filenames if ".." in f)
        return found

    def _call(self, route: str, body: dict) -> Optional[int]:
        """The route's refusal status, or None when it answered."""
        handler = self.server.ROUTES[("POST", route)]
        try:
            handler({}, body)
        except self.server.ApiError as exc:
            return exc.status
        except (ModelError, ArchetypeError, ViewError, importer.ImportError_):
            # The handler answers these with 409, as a refusal.
            return 409
        return None

    # ---- the tests --------------------------------------------------------------

    def test_every_post_route_is_accounted_for(self) -> None:
        posted = {path for method, path in self.server.ROUTES if method == "POST"}
        sets = {"WRITES": set(WRITES), "READS_ONLY": READS_ONLY, "OPENS_ANOTHER_ESTATE": OPENS_ANOTHER_ESTATE}
        for path in sorted(posted):
            holding = [name for name, members in sets.items() if path in members]
            self.assertEqual(len(holding), 1, "%s is in %s; decide whether it writes, and what names "
                                              "where" % (path, holding or "none of the three sets"))
        for name, members in sets.items():
            self.assertEqual(members - posted, set(), "%s names routes the server has not" % name)

    def test_a_hostile_name_writes_nothing(self) -> None:
        self._hostile([route for route in WRITES if route not in _ON_THE_CANVAS + _FROM_AN_UPLOAD])

    # The routes whose hostile names are taken and written, each write a
    # reload of the model: apart, so the runner gives them processes of
    # their own (`SPLIT` in tools/run_tests.py).
    def test_a_hostile_name_writes_nothing_on_the_canvas(self) -> None:
        self._hostile(_ON_THE_CANVAS)

    def test_a_hostile_name_writes_nothing_from_an_upload(self) -> None:
        self._hostile(_FROM_AN_UPLOAD)

    def _hostile(self, routes: List[str]) -> None:
        outside, dotted = self._outside(), self._dotted()
        for route in routes:
            fields = WRITES[route]
            for field in fields:
                for value in HOSTILE:
                    with self.subTest(route=route, field=field, value=value):
                        status = self._call(route, self._body(route, field, value))
                        allowed = MAY_SUCCEED.get((route, field), set())
                        if status is None:
                            self.assertTrue(allowed is None or value in allowed or value in TRIMMED,
                                            "%s took %r as %s" % (route, value, field))
                        else:
                            self.assertTrue(400 <= status < 500, status)
                        self.assertEqual(self._outside() - outside, set())
                        self.assertEqual(self._dotted() - dotted, set())
                        for token in list(self.server._STAGED):
                            self.server._unstage(token)

    def test_an_uploaded_name_cannot_steer_where_it_is_staged(self) -> None:
        """An upload is staged outside the estate on purpose, in a folder
        `mkdtemp` made; its name, with a suffix the readers take, is the one
        thing the request says about where it lands."""
        uploads = {"/api/sources/read": (".csv", _PORTFOLIO), "/api/adopt/read": (".drawio", _DRAWING.read_bytes())}
        outside = self._outside()
        for route, (suffix, data) in uploads.items():
            for value in HOSTILE:
                with self.subTest(route=route, value=value):
                    before = set(self.server._STAGED)
                    status = self._call(route, {"name": value + suffix,
                                                "data": base64.b64encode(data).decode("ascii")})
                    if status is not None:
                        self.assertTrue(400 <= status < 500, status)
                    for token in set(self.server._STAGED) - before:
                        staged = self.server._STAGED[token]
                        folder = Path(staged["dir"]).resolve()
                        self.assertEqual(folder.parent, Path(tempfile.gettempdir()).resolve())
                        landed = (folder / staged["name"]).resolve()
                        self.assertEqual(landed.parent, folder)
                        self.assertTrue(landed.is_file())
                        self.server._unstage(token)
                    self.assertEqual(self._outside() - outside, set())

    def test_a_shape_named_by_a_path_deletes_nothing(self) -> None:
        # Not a hostile name of the list: one that is a file of the estate.
        model_yaml = self.root / "10_MODEL" / "model.yaml"
        self.assertEqual(self._call("/api/archetype/delete", {"id": "../10_MODEL/model"}), 404)
        self.assertTrue(model_yaml.is_file())

    def _through_a_link(self, linked: str, write: Callable[[Path], Any]) -> None:
        """`write` on a fresh sandbox whose `linked` folder is a symbolic link
        to a folder of the test's own outside it: refused with 403, and that
        folder still empty."""
        elsewhere = Path(tempfile.mkdtemp(prefix="aac-test-link-"))
        try:
            with Sandbox() as root:
                link = root / linked
                try:
                    os.symlink(elsewhere, link, target_is_directory=True)
                except (OSError, NotImplementedError) as exc:
                    raise unittest.SkipTest("this platform refuses a symbolic link here: %s" % exc)
                try:
                    self.server.REPO_ROOT = root
                    with self.assertRaises(self.server.ApiError) as caught:
                        write(root)
                    self.assertEqual(caught.exception.status, 403)
                    self.assertEqual(os.listdir(elsewhere), [])
                finally:
                    self.server.REPO_ROOT = self.root
                    for token in list(self.server._STAGED):
                        self.server._unstage(token)
                    # The link goes before the sandbox does, so its removal
                    # never walks into the folder it names.
                    os.unlink(link)
        finally:
            remove_scratch(elsewhere, "aac-test-link-")

    def test_a_link_out_of_the_estate_is_not_followed(self) -> None:
        self._through_a_link("10_MODEL/systems", lambda _root: self.server.api_save(None, {
            "type": "systems", "id": "SYS-LINKED", "values": {
                "name": "Linked", "status": "Active", "owner_org_id": "ORG-X", "criticality": "Low"}}))

    def test_an_import_does_not_follow_a_linked_type_folder(self) -> None:
        # The importer checks an id as written, and wrote through the link.
        def import_one(root: Path) -> None:
            source = root / "linked-csv"
            source.mkdir()
            (source / "systems.csv").write_bytes(_systems_csv("SYS-LINKED"))
            self.server.api_import(None, {"source": str(source)})

        self._through_a_link("10_MODEL/systems", import_one)

    def test_a_kept_source_does_not_follow_a_linked_sources_folder(self) -> None:
        def keep_one(_root: Path) -> None:
            token = self._staged_token()
            self.server.api_sources_bring_in({}, {"token": token, "choice": self._choice(token),
                                                  "keep": "Linked portfolio"})

        self._through_a_link("60_SOURCES", keep_one)

    def test_a_shape_saves_into_the_library_it_reads_and_no_further(self) -> None:
        """An estate with no library of its own saves a new shape into the
        shipped one, outside the estate, as it always has; a hostile name
        still cannot leave that library. The shipped library here is a
        scratch copy enclosing the estate, as `shipped_library: ..` names
        it, so nothing is written into the checkout's or an installed one."""
        import shutil

        from terrane.library import LAYER_FOLDERS

        library = Path(tempfile.mkdtemp(prefix="aac-test-lib-"))
        try:
            for layer in LAYER_FOLDERS:
                shutil.copytree(REPO / layer, library / layer,
                                ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
            estate = library / "estate"
            (estate / "10_MODEL").mkdir(parents=True)
            (estate / "10_MODEL" / "model.yaml").write_text(
                "name: Probe\nsample_estate: false\nshipped_library: ..\n", encoding="utf-8")
            shape = REPO / "20_ARCHETYPES" / "azure-digital-product.yaml"

            def files() -> Set[str]:
                return {str(p) for p in library.rglob("*") if p.is_file()} | self._outside()

            self.server.REPO_ROOT = estate
            try:
                saved = self.server.api_archetype_save(None, {"text": _with_id(shape, "archetype_id", "probe-lib-shape")})
                self.assertTrue(saved["created"])
                self.assertTrue((library / "20_ARCHETYPES" / "probe-lib-shape.yaml").is_file())
                before = files()
                for value in HOSTILE:
                    with self.subTest(value=value):
                        status = self._call("/api/archetype/save", {"text": _with_id(shape, "archetype_id", value)})
                        self.assertIsNotNone(status)
                        self.assertTrue(400 <= status < 500, status)
                        self.assertEqual(files() - before, set())
                way_out = library / "20_ARCHETYPES" / ".." / ".." / "x.yaml"
                with self.assertRaises(self.server.ApiError):
                    self.server._held(way_out, library)
                with self.assertRaises(self.server.ApiError):
                    self.server._held_in_a_library(way_out)
            finally:
                self.server.REPO_ROOT = self.root
        finally:
            remove_scratch(library, "aac-test-lib-")

    def test_an_id_is_a_name_a_file_can_have(self) -> None:
        # `x.` wrote `x..yaml`, and `$` took a trailing newline.
        for refused in ("x.", "a..b", "x\n", ".x", "-x", "", "x y", "a/b"):
            self.assertIsNone(self.server.SAFE_ID.match(refused), repr(refused))
        for taken in ("x", "SYS-A", "a.b", "a_b-", "c4.context", "PRD-X-2"):
            self.assertIsNotNone(self.server.SAFE_ID.match(taken), taken)

    def test_a_block_the_model_cannot_load_leaves_nothing_behind(self) -> None:
        # A name with a NUL wrote a record the loader refused and left it,
        # and every request after it failed until the file was found. Values
        # are quoted now so that one reads back, so the reload is made to
        # fail here, once the block's files are written.
        model = self.root / "10_MODEL"
        before = {str(p): p.read_bytes() for p in model.rglob("*") if p.is_file()}
        # Dropped into an account the seed has, as test_canvas drops it, so
        # Place gets as far as writing.
        land = {"place": True, "into": [{"field": "cloud_provider", "value": "AWS"},
                                        {"field": "cloud_account", "value": "prod-lending"},
                                        {"field": "region", "value": "eu-west-2"}]}
        really_written, really_load = self.server._block_written, self.server._load_all
        for route, extra in (("/api/block/add", {}), ("/api/canvas/block", land)):
            with self.subTest(route=route):
                body = dict({"block": "public-web-tier", "name": "Broken probe"}, **extra)
                files: List[Path] = []

                def written(*args: Any) -> Any:
                    touched, paths = really_written(*args)
                    files.extend(p for p in paths if p.is_file())
                    return touched, paths

                def load() -> Any:
                    if files:
                        raise ModelError("a record that does not load")
                    return really_load()

                with mock.patch.object(self.server, "_block_written", written), \
                        mock.patch.object(self.server, "_load_all", load), \
                        self.assertRaises(self.server.ApiError) as caught:
                    self.server.ROUTES[("POST", route)]({}, body)
                self.assertTrue(files)
                self.assertEqual(caught.exception.status, 409)
                # Refused after the write, by the reload, not before it.
                self.assertIn("so nothing was kept", caught.exception.message)
                after = {str(p): p.read_bytes() for p in model.rglob("*") if p.is_file()}
                self.assertEqual(after, before)
        self.server._load_all()

    def test_held(self) -> None:
        inside = self.root / "10_MODEL" / "a.yaml"
        self.assertEqual(self.server._held(inside), inside)
        self.assertEqual(self.server._held(self.root), self.root)
        for way_out in (self.root / ".." / "a.yaml", self.root.parent / "repo-other" / "a.yaml",
                        Path("\\\\host\\share\\x"), self.root / "a\x00b"):
            with self.subTest(path=str(way_out)):
                with self.assertRaises(self.server.ApiError) as caught:
                    self.server._held(way_out)
                self.assertEqual(caught.exception.status, 403)
                self.assertEqual(caught.exception.message, "that is outside this estate; nothing was written")


class TestPinned(ServedApp):
    """One estate, held to it: what `--pinned` turns off, and that the app
    unpinned still does all of it."""

    def test_the_routes_that_open_another_estate_refuse(self) -> None:
        before = self.server.REPO_ROOT
        other = Path(tempfile.gettempdir()) / "aac-never-made"
        bodies = {"/api/estate/open": {"path": str(other)},
                  "/api/estate/start": {"name": "Other", "folder": str(other)},
                  "/api/estate/join": {"url": "https://example.invalid/x.git", "into": str(other)}}
        self.assertEqual(set(bodies), OPENS_ANOTHER_ESTATE)
        with mock.patch.object(self.server, "PINNED", True):
            for route, body in bodies.items():
                with self.subTest(route=route):
                    with self.assertRaises(self.server.ApiError) as caught:
                        self.server.ROUTES[("POST", route)]({}, body)
                    self.assertEqual(caught.exception.status, 403)
                    self.assertEqual(caught.exception.message, "this app serves one estate")
        self.assertEqual(self.server.REPO_ROOT, before)
        self.assertFalse(other.exists())

    def test_the_estates_are_the_open_one_with_a_name_and_no_suggestion(self) -> None:
        with mock.patch.object(self.server, "PINNED", True):
            listed = self.server.api_estates({}, {})
        self.assertEqual(len(listed["estates"]), 1)
        self.assertNotIn("suggest", listed)
        card = listed["estates"][0]
        self.assertTrue(card["current"])
        for separator in ("/", "\\"):
            self.assertNotIn(separator, card["path"])

    def test_unpinned_the_estates_keep_their_suggestion_and_whole_paths(self) -> None:
        listed = self.server.api_estates({}, {})
        self.assertIn("suggest", listed)
        self.assertEqual(listed["estates"][0]["path"], str(self.server.REPO_ROOT))

    def test_the_overview_says_pinned_only_when_it_is(self) -> None:
        _a_light_overview(self, self.server)
        self.assertNotIn("pinned", self.server.api_overview({}, {}))
        with mock.patch.object(self.server, "PINNED", True):
            self.assertIs(self.server.api_overview({}, {})["pinned"], True)

    def _boom(self, *_args: Any) -> None:
        raise RuntimeError("C:\\secret\\path")

    def test_an_unexpected_error_keeps_its_text_out_of_the_answer_when_pinned(self) -> None:
        route = {("GET", "/api/boom"): self._boom}
        with mock.patch.dict(self.server.ROUTES, route), \
                mock.patch.object(sys, "stderr", io.StringIO()) as log:
            with mock.patch.object(self.server, "PINNED", True):
                status, body = self._get("/api/boom")
            self.assertEqual(status, 500)
            self.assertNotIn(b"secret", body)
            self.assertEqual(json.loads(body)["error"], "the app could not do that; the reason is in its log")
            # The trace still goes to the log, where the operator reads it.
            self.assertIn("secret", log.getvalue())

    def test_an_unexpected_error_keeps_its_text_when_unpinned(self) -> None:
        with mock.patch.dict(self.server.ROUTES, {("GET", "/api/boom"): self._boom}), \
                mock.patch.object(sys, "stderr", io.StringIO()):
            status, body = self._get("/api/boom")
        self.assertEqual(status, 500)
        self.assertIn("RuntimeError", json.loads(body)["error"])

    def test_a_folder_named_in_a_request_is_not_read_when_pinned(self) -> None:
        with mock.patch.object(self.server, "PINNED", True):
            with self.assertRaises(self.server.ApiError) as caught:
                self.server.api_import({}, {"source": str(self.server.REPO_ROOT)})
        self.assertEqual(caught.exception.status, 403)
        self.assertEqual(caught.exception.message, "this app serves one estate")

    def test_a_folder_named_in_a_request_is_read_when_unpinned(self) -> None:
        # Past the pin, to the check on what the request names.
        with self.assertRaises(self.server.ApiError) as caught:
            self.server.api_import({}, {})
        self.assertEqual(caught.exception.status, 400)

    def test_main_pins_and_leaves_the_module_as_it_found_it(self) -> None:
        seen = []

        class Stopped:
            def __init__(self, *_args) -> None:
                seen.append(self.__class__)

            def serve_forever(self) -> None:
                seen.append(self_server.PINNED)
                raise KeyboardInterrupt

            def server_close(self) -> None:
                pass

        self_server = self.server
        with mock.patch.object(self.server, "ALLOWED_HOSTS", set(self.server.ALLOWED_HOSTS)), \
                mock.patch.object(self.server, "REPO_ROOT", self.server.REPO_ROOT), \
                mock.patch.object(self.server, "PINNED", False), \
                mock.patch.object(self.server, "Server", Stopped), redirect_stdout(io.StringIO()):
            self.assertEqual(self.server.main(["--root", str(self.server.REPO_ROOT), "--pinned"]), 0)
            self.assertIn(True, seen)
            self.assertEqual(self.server.main(["--root", str(self.server.REPO_ROOT)]), 0)
            self.assertFalse(seen[-1])

    def test_the_command_forwards_pinned_and_allow_host(self) -> None:
        from terrane import cli

        args = cli.build_parser().parse_args(["app", "--pinned", "--allow-host", "a.example",
                                              "--allow-host", "b.example", "--no-browser"])
        taken: List[List[str]] = []

        class Module:
            @staticmethod
            def main(argv: List[str]) -> int:
                taken.append(argv)
                return 0

        class Spec:
            loader = mock.Mock()

        with mock.patch("importlib.util.spec_from_file_location", return_value=Spec), \
                mock.patch("importlib.util.module_from_spec", return_value=Module):
            self.assertEqual(cli.cmd_app(args), 0)
        self.assertEqual(taken[0].count("--pinned"), 1)
        self.assertEqual([taken[0][i + 1] for i, a in enumerate(taken[0]) if a == "--allow-host"],
                         ["a.example", "b.example"])
        plain = cli.build_parser().parse_args(["app", "--no-browser"])
        taken.clear()
        with mock.patch("importlib.util.spec_from_file_location", return_value=Spec), \
                mock.patch("importlib.util.module_from_spec", return_value=Module):
            cli.cmd_app(plain)
        self.assertNotIn("--pinned", taken[0])
        self.assertNotIn("--allow-host", taken[0])


class TestPinnedKeepsThePathOut(ServedApp):
    """The estate's whole path says where the server keeps the folder, which
    is not for everyone who opens a pinned app. It was kept out of the
    estate list, and then found in the overview and the project page; so
    every GET route is searched."""

    #: GET routes that need a parameter to answer, so an empty query is
    #: refused or finds nothing; their answers are not searched.
    NEEDS_A_PARAMETER = {
        "/api/entity": "an id", "/api/focus": "an id", "/api/source": "an id", "/api/view": "a view id",
        "/api/connect/options": "an id", "/api/archetype": "a shape id", "/api/entity/source": "an id",
        "/api/table": "a type", "/api/impact": "an id", "/api/relations": "a relation",
        "/api/assemble/open": "an instance", "/api/needs/view": "a view", "/api/needs/records": "a view",
        "/api/canvas/rev": "a draft's id (TestDraftsAreHeld asks it with one)",
        "/api/graph": "a view", "/api/diff": "a revision", "/api/outline": "a view",
        "/api/compose/options": "a view", "/api/chunks": "a view",
        "/api/cmdb/drift": "a CMDB export to compare with",
        "/api/team": "a team server (test_team_served.py asks it on one)",
    }

    def _spellings(self) -> List[str]:
        root = str(self.server.REPO_ROOT)
        return list({root.lower(), root.replace("\\", "/").lower(), root.replace("/", "\\").lower()})

    def test_the_overview_and_the_project_page_name_the_folder_only(self) -> None:
        with mock.patch.object(self.server, "PINNED", True):
            for path in (self.server.api_overview({}, {})["estate"]["path"], self.server.api_project({}, {})["path"]):
                for separator in ("/", "\\"):
                    self.assertNotIn(separator, path)

    def test_no_get_route_answers_with_the_whole_path_when_pinned(self) -> None:
        searched, skipped = [], []
        # And none runs git: `git -C` walks up to the nearest repository,
        # and an estate inside another checkout answered with that history
        # and a remote with a token in it.
        recorder = _GitRecorder()
        with mock.patch.object(self.server, "PINNED", True), mock.patch("subprocess.run", recorder):
            for (method, path), handler in sorted(self.server.ROUTES.items()):
                if method != "GET":
                    continue
                try:
                    answer = handler({}, {})
                except Exception:  # noqa: BLE001 -- refused for want of a parameter, or nothing to answer with
                    skipped.append(path)
                    continue
                if isinstance(answer, tuple):
                    answer = answer[0]
                text = (answer.decode("utf-8", "replace") if isinstance(answer, bytes)
                        else answer if isinstance(answer, str) else json.dumps(answer, default=str)).lower()
                searched.append(path)
                for spelling in self._spellings():
                    # JSON writes a backslash as two.
                    self.assertNotIn(spelling, text.replace("\\\\", "\\"), path)
        self.assertIn("/api/overview", searched)
        self.assertIn("/api/project", searched)
        self.assertEqual(recorder.git, [])
        self.assertEqual(set(skipped) - set(self.NEEDS_A_PARAMETER), set(), "refused with no parameter, and not listed")

    def _failing(self, error: Exception) -> Callable[..., None]:
        def route(*_args: Any) -> None:
            raise error

        return route

    def test_an_error_names_a_file_from_the_estates_root_when_pinned(self) -> None:
        from terrane.model import ModelError

        whole = str(self.server.REPO_ROOT / "10_MODEL" / "systems" / "a.yaml")
        for variant in (whole, whole.replace("\\", "/"), whole.upper()):
            route = {("GET", "/api/boom"): self._failing(ModelError("%s: bad field" % variant))}
            with mock.patch.dict(self.server.ROUTES, route):
                with mock.patch.object(self.server, "PINNED", True):
                    status, body = self._get("/api/boom")
            self.assertEqual(status, 409)
            error = json.loads(body)["error"]
            self.assertIn("10_MODEL", error.upper())
            self.assertIn("bad field", error)
            for spelling in self._spellings():
                self.assertNotIn(spelling, error.lower())
        with mock.patch.dict(self.server.ROUTES, {("GET", "/api/boom"): self._failing(ModelError(whole + ": bad"))}):
            status, body = self._get("/api/boom")
        self.assertEqual(json.loads(body)["error"], whole + ": bad")

    def test_a_refusal_names_a_file_from_the_estates_root_when_pinned(self) -> None:
        whole = str(self.server.REPO_ROOT / "10_MODEL" / "a.yaml")
        route = {("GET", "/api/boom"): self._failing(self.server.ApiError("no such file " + whole, 404))}
        with mock.patch.dict(self.server.ROUTES, route), mock.patch.object(self.server, "PINNED", True):
            status, body = self._get("/api/boom")
        self.assertEqual(status, 404)
        self.assertEqual(json.loads(body)["error"], "no such file " + whole[len(str(self.server.REPO_ROOT)):].lstrip("/\\"))


_DRAFT = """\
view_id: %s
title: Drafted here
category: Application
kind: diagram
scope:
  pin: [SYS-STATEMENTS]
rev: 3
"""


class TestDraftsAreHeld(ServedApp):
    """A draft diagram is kept in a folder outside the estate, the one
    whoever starts the server names; a request names a draft in it by its
    id, and reaches nothing else."""

    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp(prefix="aac-test-drafts-"))
        self.addCleanup(remove_scratch, self.folder, "aac-test-drafts-")
        self.drafts = self.folder / "drafts"
        self.drafts.mkdir()
        patch = mock.patch.object(self.server, "DRAFTS", self.drafts)
        patch.start()
        self.addCleanup(patch.stop)

    def _draft(self, name: str, folder: Optional[Path] = None) -> Path:
        path = (folder or self.drafts) / (name + ".view.yaml")
        path.write_text(_DRAFT % name, encoding="utf-8")
        return path

    def test_pinned_a_draft_is_followed_and_kept(self) -> None:
        draft = self._draft("draft-kept-0a1b2c")
        with mock.patch.object(self.server, "PINNED", True):
            status, body = self._get("/api/canvas/rev?id=draft-kept-0a1b2c")
            self.assertEqual((status, json.loads(body)["rev"]), (200, 3))
            status, body = self._post("/api/canvas/keep", {"id": "draft-kept-0a1b2c"})
        self.assertEqual(status, 200, body)
        self.assertFalse(draft.exists())
        self.assertTrue((self.server.REPO_ROOT / json.loads(body)["path"]).is_file())

    def test_a_draft_linked_out_of_the_folder_is_not_followed(self) -> None:
        kept_out = self._draft("draft-linked", self.folder)
        before = kept_out.read_bytes()
        try:
            os.symlink(kept_out, self.drafts / "draft-linked.view.yaml")
        except (OSError, NotImplementedError) as exc:
            raise unittest.SkipTest("this platform refuses a symbolic link here: %s" % exc)
        for call in (lambda: self.server.api_view({"id": ["draft-linked"]}, {}),
                     lambda: self.server.api_canvas_rev({"id": ["draft-linked"]}, {}),
                     lambda: self.server.api_canvas_save({}, {"id": "draft-linked", "data": {"title": "x"}}),
                     lambda: self.server.api_canvas_keep({}, {"id": "draft-linked"})):
            with self.assertRaises(self.server.ApiError) as caught:
                call()
            self.assertEqual(caught.exception.status, 403)
        self.assertEqual(kept_out.read_bytes(), before)

    def test_every_draft_path_is_held(self) -> None:
        # The link's test is skipped where links cannot be made, so the
        # check itself is asked for here.
        self._draft("draft-asked")
        with mock.patch.object(self.server, "_held", wraps=self.server._held) as held:
            self.server._draft_file("draft-asked")
        self.assertEqual([c.args for c in held.call_args_list],
                         [(self.drafts / "draft-asked.view.yaml", self.drafts)])

    def test_a_drafts_id_ends_where_it_ends(self) -> None:
        # `$` lets a trailing newline in, and it became part of a file's name.
        self.assertIsNone(self.server.DRAFT_ID.match("draft-a\n"))

    def test_pinned_the_drafts_folder_is_cut_from_an_error(self) -> None:
        # Not under the temporary folder, whose path is cut already.
        place = Path(os.path.abspath("/srv/drafts-of-ours"))
        with mock.patch.object(self.server, "PINNED", True), mock.patch.object(self.server, "DRAFTS", place):
            said = self.server._scrub("the draft does not read: %s: bad" % (place / "draft-a.view.yaml"))
        self.assertEqual(said, "the draft does not read: draft-a.view.yaml: bad")

    def test_main_takes_a_folder_of_drafts_when_pinned(self) -> None:
        seen = []

        class Stopped:
            def __init__(self, *_args) -> None:
                pass

            def serve_forever(self) -> None:
                seen.append((module.PINNED, module.DRAFTS))
                raise KeyboardInterrupt

            def server_close(self) -> None:
                pass

        module = self.server
        with mock.patch.object(module, "ALLOWED_HOSTS", set(module.ALLOWED_HOSTS)), \
                mock.patch.object(module, "REPO_ROOT", module.REPO_ROOT), \
                mock.patch.object(module, "PINNED", False), \
                mock.patch.object(module, "Server", Stopped), redirect_stdout(io.StringIO()):
            module.main(["--root", str(module.REPO_ROOT), "--pinned", "--drafts", str(self.drafts)])
        self.assertEqual(seen, [(True, self.drafts.resolve())])


class TestPinnedLibrary(unittest.TestCase):
    """An estate with no library of its own saves a shape or part into the
    shipped one. Pinned, that is a write into a library other apps on the
    same install read, and is refused; unpinned it works as it always has."""

    NO_LIBRARY = "this estate has no library of its own; nothing was written"

    @classmethod
    def setUpClass(cls) -> None:
        sys.path.insert(0, str(REPO / "80_APP" / "app"))
        import server

        cls.server = importlib.reload(server)

    def setUp(self) -> None:
        import shutil

        from terrane.library import LAYER_FOLDERS

        # The shipped library is a scratch copy enclosing the estate, as
        # `shipped_library: ..` names it, so nothing is written into the
        # checkout's or an installed one.
        self.library = Path(tempfile.mkdtemp(prefix="aac-test-lib-"))
        self.addCleanup(remove_scratch, self.library, "aac-test-lib-")
        for layer in LAYER_FOLDERS:
            shutil.copytree(REPO / layer, self.library / layer,
                            ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
        self.estate = self.library / "estate"
        (self.estate / "10_MODEL").mkdir(parents=True)
        (self.estate / "10_MODEL" / "model.yaml").write_text(
            "name: Probe\nsample_estate: false\nshipped_library: ..\n", encoding="utf-8")
        self.shape = REPO / "20_ARCHETYPES" / "azure-digital-product.yaml"
        patch = mock.patch.object(self.server, "REPO_ROOT", self.estate)
        patch.start()
        self.addCleanup(patch.stop)

    def _library_files(self) -> Set[str]:
        return {str(p) for p in self.library.rglob("*") if p.is_file()}

    def _refused(self, call: Callable[[], Any]) -> None:
        before = self._library_files()
        with mock.patch.object(self.server, "PINNED", True):
            with self.assertRaises(self.server.ApiError) as caught:
                call()
        self.assertEqual(caught.exception.status, 403)
        self.assertEqual(caught.exception.message, self.NO_LIBRARY)
        self.assertEqual(self._library_files(), before)

    def test_a_shape_is_not_saved_into_the_shipped_library_when_pinned(self) -> None:
        text = _with_id(self.shape, "archetype_id", "probe-pinned-shape")
        self._refused(lambda: self.server.api_archetype_save(None, {"text": text}))

    def test_a_shape_is_saved_into_the_shipped_library_when_unpinned(self) -> None:
        text = _with_id(self.shape, "archetype_id", "probe-open-shape")
        self.assertTrue(self.server.api_archetype_save(None, {"text": text})["created"])
        self.assertTrue((self.library / "20_ARCHETYPES" / "probe-open-shape.yaml").is_file())

    def test_a_shape_is_not_deleted_from_the_shipped_library_when_pinned(self) -> None:
        text = _with_id(self.shape, "archetype_id", "probe-kept-shape")
        self.server.api_archetype_save(None, {"text": text})
        self._refused(lambda: self.server.api_archetype_delete(None, {"id": "probe-kept-shape"}))
        self.assertTrue((self.library / "20_ARCHETYPES" / "probe-kept-shape.yaml").is_file())

    def test_a_part_is_not_saved_into_the_shipped_library_when_pinned(self) -> None:
        self._refused(lambda: self.server.api_module_save(None, {"text": _MODULE % "probe-pinned-part"}))

    def test_a_part_is_saved_into_the_shipped_library_when_unpinned(self) -> None:
        self.server.api_module_save(None, {"text": _MODULE % "probe-open-part"})
        self.assertTrue(any("probe-open-part" in p.read_text(encoding="utf-8")
                            for p in (self.library / "28_MODULES").glob("*.yaml")))

    def test_a_shape_saved_with_a_product_is_not_put_in_the_shipped_library_when_pinned(self) -> None:
        # An assembly binds to the estate's landing zone, so this estate
        # has the sample's records, and still no library of its own.
        import shutil

        for source in (REPO / "10_MODEL").iterdir():
            if source.name != "model.yaml":
                target = self.estate / "10_MODEL" / source.name
                (shutil.copytree if source.is_dir() else shutil.copy)(source, target)
        # Its answers too, which the sample's shapes ask the estate for.
        settings = (REPO / "10_MODEL" / "model.yaml").read_text(encoding="utf-8")
        kept = [line for line in settings.splitlines() if not line.startswith("shipped_library:")]
        (self.estate / "10_MODEL" / "model.yaml").write_text(
            "\n".join(kept) + "\nshipped_library: ..\n", encoding="utf-8")
        body = dict(_ASSEMBLY, id="PRD-PINNED-SHAPE", saveShape={"id": "probe-pinned-assembled", "title": "Probe"})
        self._refused(lambda: self.server.api_assemble_create(None, body))


class TestPinnedKeepsTheEstatesOwnLibrary(ServedApp):
    def test_a_shape_saves_in_an_estate_whose_library_is_its_own(self) -> None:
        shape = REPO / "20_ARCHETYPES" / "azure-digital-product.yaml"
        with mock.patch.object(self.server, "PINNED", True):
            saved = self.server.api_archetype_save(None, {"text": _with_id(shape, "archetype_id", "probe-own-shape")})
        self.assertTrue(saved["created"])
        self.assertTrue((self.server.REPO_ROOT / "20_ARCHETYPES" / "probe-own-shape.yaml").is_file())


class TestWhoItIsFrom(ServedApp):
    """The seam a sign-in proxy fills: who a request is from, read from a
    header the proxy sets. Nothing here signs anyone in."""

    HEADER = "X-Terrane-User"

    def setUp(self) -> None:
        patch = mock.patch.object(self.server, "USER_HEADER", self.HEADER)
        patch.start()
        self.addCleanup(patch.stop)
        _a_light_overview(self, self.server)

    def _who(self, who: str, path: str = "/api/overview") -> Tuple[int, bytes]:
        return self._send("GET", path, headers={self.HEADER: who})

    def test_unset_nothing_is_asked_and_the_overview_has_no_user(self) -> None:
        with mock.patch.object(self.server, "USER_HEADER", ""):
            status, body = self._get("/api/overview")
            self.assertEqual(status, 200)
            self.assertNotIn("user", json.loads(body))
            self.assertEqual(self.server.current_user(), "")

    def test_a_request_without_the_header_is_refused(self) -> None:
        status, body = self._get("/api/overview")
        self.assertEqual(status, 401)
        self.assertEqual(json.loads(body), {"error": "sign in"})

    def test_a_header_that_is_empty_or_blank_counts_as_absent(self) -> None:
        for value in ("", "   "):
            self.assertEqual(self._who(value)[0], 401, repr(value))

    def test_the_header_names_who_the_overview_says(self) -> None:
        status, body = self._who("ada@example.com")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["user"], "ada@example.com")

    def test_the_value_is_trimmed_and_not_judged(self) -> None:
        status, body = self._who("  not an address  ")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["user"], "not an address")

    def test_the_page_and_its_files_are_served_without_it(self) -> None:
        self.assertEqual(self._get("/index.html")[0], 200)

    def test_a_change_without_the_header_is_refused_before_its_body_is_read(self) -> None:
        status, body = self._send("POST", "/api/records/undo", b"{}", {"Content-Type": "text/plain"})
        self.assertEqual(status, 401)
        self.assertEqual(json.loads(body)["error"], "sign in")

    def test_the_routes_outside_the_table_need_it_too(self) -> None:
        for path in ("/api/svg", "/api/adopt/picture", "/api/export/estate"):
            status, body = self._get(path)
            self.assertEqual(status, 401, path)
            self.assertEqual(json.loads(body)["error"], "sign in")

    def test_the_host_check_still_comes_first(self) -> None:
        self.assertEqual(self._get("/api/overview", host="evil.example")[0], 403)

    def test_two_requests_at_once_each_read_their_own_user(self) -> None:
        import time

        def slow(_query, _body) -> dict:
            time.sleep(0.2)
            return {"who": self.server.current_user()}

        seen: Dict[str, str] = {}

        def ask(who: str) -> None:
            seen[who] = json.loads(self._who(who, "/api/whoami")[1])["who"]

        with mock.patch.dict(self.server.ROUTES, {("GET", "/api/whoami"): slow}):
            threads = [threading.Thread(target=ask, args=(w,)) for w in ("ada@example.com", "bo@example.com")]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        self.assertEqual(seen, {"ada@example.com": "ada@example.com", "bo@example.com": "bo@example.com"})

    def test_a_route_that_raised_leaves_no_user_behind(self) -> None:
        # A value left by a request that failed would be read as the next
        # one's on a thread that serves more than one.
        recorded: List[str] = []

        def boom(_query, _body) -> dict:
            recorded.append(self.server.current_user())
            raise RuntimeError("boom")

        def peek(_query, _body) -> dict:
            recorded.append(self.server.current_user())
            return {}

        routes = {("GET", "/api/boom"): boom, ("GET", "/api/peek"): peek}
        with mock.patch.dict(self.server.ROUTES, routes), mock.patch.object(sys, "stderr", io.StringIO()):
            self.assertEqual(self._who("ada@example.com", "/api/boom")[0], 500)
            with mock.patch.object(self.server, "USER_HEADER", ""):
                self.assertEqual(self._get("/api/peek")[0], 200)
        self.assertEqual(recorded, ["ada@example.com", ""])

    def test_the_value_is_cleared_when_the_request_ends(self) -> None:
        # Straight on the handler's own thread, where a route that raised
        # would leave it set if the clearing were not in a finally.
        seen: List[str] = []

        class Probe(self.server.Handler):
            def __init__(self) -> None:  # no socket: only _handle's own steps run
                self.headers = {"Host": "127.0.0.1", TestWhoItIsFrom.HEADER: "ada@example.com"}
                self.path = "/api/boom"
                self.command = "GET"

            def _json(self, status: int, data: Any) -> None:
                seen.append(str(status))

        def boom(_query, _body) -> dict:
            seen.append(self.server.current_user())
            raise RuntimeError("boom")

        with mock.patch.dict(self.server.ROUTES, {("GET", "/api/boom"): boom}), \
                mock.patch.object(sys, "stderr", io.StringIO()):
            Probe()._handle("GET")
        self.assertEqual(seen, ["ada@example.com", "500"])
        self.assertEqual(self.server.current_user(), "")

    def test_main_refuses_the_header_when_the_app_is_not_pinned(self) -> None:
        err = io.StringIO()
        with mock.patch.object(self.server, "ALLOWED_HOSTS", set(self.server.ALLOWED_HOSTS)), \
                mock.patch.object(self.server, "REPO_ROOT", self.server.REPO_ROOT), \
                mock.patch.object(self.server, "PINNED", False), \
                mock.patch.object(self.server, "USER_HEADER", ""), \
                mock.patch.object(sys, "stderr", err):
            self.assertEqual(self.server.main(["--user-header", "X", "--root", str(self.server.REPO_ROOT)]), 2)
            self.assertEqual(self.server.USER_HEADER, "")
            self.assertEqual(self.server.PINNED, False)
        self.assertIn("--pinned", err.getvalue())

    def test_main_takes_the_header_when_pinned(self) -> None:
        class Stopped:
            def __init__(self, *_args) -> None:
                pass

            def serve_forever(self) -> None:
                raise KeyboardInterrupt

            def server_close(self) -> None:
                pass

        with mock.patch.object(self.server, "ALLOWED_HOSTS", set(self.server.ALLOWED_HOSTS)), \
                mock.patch.object(self.server, "REPO_ROOT", self.server.REPO_ROOT), \
                mock.patch.object(self.server, "PINNED", False), \
                mock.patch.object(self.server, "USER_HEADER", ""), \
                mock.patch.object(self.server, "Server", Stopped), redirect_stdout(io.StringIO()):
            self.assertEqual(self.server.main(["--user-header", "X-U", "--pinned",
                                               "--root", str(self.server.REPO_ROOT)]), 0)
            self.assertEqual(self.server.USER_HEADER, "X-U")

    def test_the_command_forwards_the_header(self) -> None:
        from terrane import cli

        class Module:
            @staticmethod
            def main(argv: List[str]) -> int:
                taken.append(argv)
                return 0

        class Spec:
            loader = mock.Mock()

        taken: List[List[str]] = []
        for extra, expect in ((["--pinned", "--user-header", "X-U"], ["X-U"]), ([], [])):
            args = cli.build_parser().parse_args(["app", "--no-browser"] + extra)
            taken.clear()
            with mock.patch("importlib.util.spec_from_file_location", return_value=Spec), \
                    mock.patch("importlib.util.module_from_spec", return_value=Module):
                self.assertEqual(cli.cmd_app(args), 0)
            self.assertEqual([taken[0][i + 1] for i, a in enumerate(taken[0]) if a == "--user-header"], expect)


def _aliases(levels: int = 8) -> str:
    """Lines that make a record's description ten to the `levels` copies of
    `a` in a few hundred bytes, as the security review saved them."""
    lines = ["l0: &l0 [a,a,a,a,a,a,a,a,a,a]"]
    lines += ["l%d: &l%d [%s]" % (i, i, ",".join(["*l%d" % (i - 1)] * 10)) for i in range(1, levels + 1)]
    return "\n".join(lines) + "\ndescription: *l%d\n" % levels


class _GitRecorder:
    """`subprocess.run` that notes every git command and runs the rest."""

    def __init__(self) -> None:
        import subprocess

        self.real = subprocess.run
        self.git: List[List[str]] = []

    def __call__(self, argv, *args, **kwargs):
        if argv and str(argv[0]) == "git":
            self.git.append(list(argv))
        return self.real(argv, *args, **kwargs)


class TestTheReviewsFindings(ServedApp):
    """What the security review of 2026-12-01 found in the app and the
    loader, each held here: aliases, git, staged uploads, error text, and
    how a refused request's body is let go."""

    def tearDown(self) -> None:
        for token in list(self.server._STAGED):
            self.server._unstage(token)

    # ---- H1: a record of nested aliases --------------------------------------

    def test_a_record_of_nested_aliases_is_refused_and_not_saved(self) -> None:
        from terrane import loader

        if loader._pyyaml is None:
            raise unittest.SkipTest("the bundled reader reads aliases as text")
        source = self.server.api_entity_source({"id": ["SYS-STATEMENTS"]}, None)
        path = self.server.REPO_ROOT / source["path"]
        before = path.read_bytes()
        text = source["text"].replace("\ndescription:", "\nformer_description:") + _aliases()
        status, body = self._post("/api/entity/source/save", {"id": "SYS-STATEMENTS", "text": text})
        self.assertTrue(400 <= status < 500, (status, body[:200]))
        self.assertIn("anchors and aliases are not read", json.loads(body)["error"])
        self.assertEqual(path.read_bytes(), before)

    # ---- M3: the enclosing repository's history and remote --------------------

    def test_pinned_the_log_is_empty_and_no_git_runs(self) -> None:
        recorder = _GitRecorder()
        with mock.patch("subprocess.run", recorder), mock.patch.object(self.server, "PINNED", True):
            log = self.server.api_log({}, {})
        self.assertEqual(log["commits"], [])
        self.assertEqual(recorder.git, [])

    def test_pinned_changes_between_revisions_are_refused_and_no_git_runs(self) -> None:
        recorder = _GitRecorder()
        with mock.patch("subprocess.run", recorder), mock.patch.object(self.server, "PINNED", True):
            for query in ({}, {"since": ["HEAD~3"], "until": ["HEAD"]}):
                with self.assertRaises(self.server.ApiError) as caught:
                    self.server.api_diff(query, {})
                self.assertEqual(caught.exception.status, 403)
        self.assertEqual(recorder.git, [])

    def test_unpinned_changes_between_revisions_still_ask_git(self) -> None:
        recorder = _GitRecorder()
        with mock.patch("subprocess.run", recorder):
            try:
                self.server.api_diff({}, {})
            except self.server.ApiError:
                pass  # the sandbox is no repository; asking is what is held
        self.assertTrue(recorder.git)

    def test_unpinned_the_log_still_asks_git(self) -> None:
        recorder = _GitRecorder()
        with mock.patch("subprocess.run", recorder):
            self.server.api_log({}, {})
        self.assertTrue(any("log" in argv for argv in recorder.git))

    def test_pinned_the_project_has_no_repository_and_no_git_runs(self) -> None:
        recorder = _GitRecorder()
        with mock.patch("subprocess.run", recorder), mock.patch.object(self.server, "PINNED", True):
            project = self.server.api_project({}, {})
        self.assertIsNone(project["git"])
        self.assertEqual(recorder.git, [])

    def test_unpinned_the_project_names_its_branch_and_remote(self) -> None:
        recorder = _GitRecorder()
        with mock.patch("subprocess.run", recorder):
            project = self.server.api_project({}, {})
        self.assertEqual(set(project["git"]), {"branch", "remote"})
        self.assertTrue(recorder.git)

    def test_the_pinned_page_leaves_out_the_repository_row(self) -> None:
        # The page's facts are an array whose rows are left out by a null in
        # their place; the Repository row is the only one that says it, and
        # the guard is the row's own, as the Folder row's is.
        script = (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")
        rows = [line.strip() for line in script.splitlines() if re.search(r'\["Repository",', line)]
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0].startswith('isPinned() ? null : ["Repository", p.git'), rows[0])
        folder = [line.strip() for line in script.splitlines() if '["Folder", p.path]' in line]
        self.assertEqual(folder, ['isPinned() ? null : ["Folder", p.path],'])

    # ---- M4: staged uploads let go --------------------------------------------

    _CSV = b"system_id,name\nSYS-A,A\n"

    def _stage_at(self, when: float) -> str:
        with mock.patch.object(self.server, "_clock", lambda: when):
            return self.server._stage("probe.csv", self._CSV)["token"]

    def test_an_upload_older_than_an_hour_goes_when_the_next_is_staged(self) -> None:
        old = self._stage_at(0.0)
        folder = self.server._STAGED[old]["dir"]
        kept = self._stage_at(3599.0)
        self.assertIn(old, self.server._STAGED)
        self._stage_at(3601.0)
        self.assertNotIn(old, self.server._STAGED)
        self.assertFalse(Path(folder).exists())
        self.assertIn(kept, self.server._STAGED)

    def test_at_most_twenty_uploads_are_kept_the_oldest_going_first(self) -> None:
        tokens = [self._stage_at(float(i)) for i in range(self.server._STAGED_MOST + 3)]
        self.assertEqual(len(self.server._STAGED), self.server._STAGED_MOST)
        self.assertEqual(set(self.server._STAGED), set(tokens[3:]))

    def test_a_drawing_staged_lets_go_of_old_uploads_too(self) -> None:
        old = self._stage_at(0.0)
        with mock.patch.object(self.server, "_clock", lambda: 7200.0):
            self.server._stage_drawing("sample.drawio", _DRAWING.read_bytes())
        self.assertNotIn(old, self.server._STAGED)

    # ---- error text when pinned -----------------------------------------------

    def _temp_spellings(self) -> List[str]:
        forms = {tempfile.gettempdir(), str(Path(tempfile.gettempdir()).resolve())}
        return sorted({f.replace(a, b).lower() for f in forms for a, b in (("/", "\\"), ("\\", "/"))})

    def test_pinned_the_temporary_folder_is_cut_from_an_error(self) -> None:
        staged = Path(tempfile.gettempdir()) / "terrane-drawing-abc" / "x.yaml"
        with mock.patch.object(self.server, "PINNED", True):
            for text in (str(staged), str(staged).replace("\\", "/"), str(staged).upper()):
                scrubbed = self.server._scrub(text + ": while parsing")
                for spelling in self._temp_spellings():
                    self.assertNotIn(spelling, scrubbed.lower(), text)
                self.assertIn("x.yaml: while parsing", scrubbed.replace("X.YAML", "x.yaml").replace(
                    "WHILE PARSING", "while parsing"))
        self.assertEqual(self.server._scrub(str(staged)), str(staged))

    def test_pinned_a_drawing_that_does_not_read_names_no_temporary_folder(self) -> None:
        data = base64.b64encode(b"a: [\n").decode("ascii")
        with mock.patch.object(self.server, "PINNED", True):
            status, body = self._post("/api/adopt/read", {"name": "x.yaml", "data": data})
        self.assertEqual(status, 422)
        error = json.loads(body)["error"].lower()
        self.assertIn("x.yaml", error)
        for spelling in self._temp_spellings():
            self.assertNotIn(spelling, error.replace("\\\\", "\\"))

    def test_the_estates_path_is_cut_only_where_a_name_ends(self) -> None:
        root = str(self.server.REPO_ROOT)
        with mock.patch.object(self.server, "PINNED", True):
            # `C:\estates\a` inside `C:\estates\ab\file` became `b\file`.
            # The sandbox lies in the temporary folder, which is cut too; the
            # neighbor keeps the rest of its name whole.
            neighbor = root + "b" + os.sep + "file.yaml"
            temp = tempfile.gettempdir()
            self.assertTrue(neighbor.startswith(temp))
            self.assertEqual(self.server._scrub(neighbor), neighbor[len(temp):].lstrip("/\\"))
            self.assertEqual(self.server._scrub(root + os.sep + "10_MODEL" + os.sep + "a.yaml: bad"),
                             "10_MODEL" + os.sep + "a.yaml: bad")
            self.assertEqual(self.server._scrub("in " + root), "in ")
            self.assertEqual(self.server._scrub(root + ": gone"), ": gone")

    # ---- the body of a refused request ----------------------------------------

    def _probe(self, headers: Dict[str, str], body: bytes, path: str = "/api/records/undo") -> Tuple[Any, bytes]:
        """The handler's own steps on a request with no socket: what it read
        of `body`, and what it wrote."""
        server = self.server

        class Probe(server.Handler):
            def __init__(self) -> None:
                self.headers = headers
                self.path = path
                self.command = "POST"
                self.request_version = "HTTP/1.0"
                self.requestline = "POST %s HTTP/1.0" % path
                self.client_address = ("127.0.0.1", 0)
                self.close_connection = False
                self.rfile = io.BytesIO(body)
                self.wfile = io.BytesIO()

        probe = Probe()
        with mock.patch.object(sys, "stderr", io.StringIO()):
            probe._handle("POST")
        return probe, probe.wfile.getvalue()

    def test_a_refused_small_body_is_read_and_let_go_before_the_answer(self) -> None:
        # Unread, the bytes turned the close into a reset, and the client
        # lost the answer: WinError 10053 in the suite.
        probe, written = self._probe({"Host": "evil.example", "Content-Length": "2"}, b"{}and more")
        self.assertEqual(probe.rfile.tell(), 2)
        self.assertIn(b" 403 ", written.split(b"\r\n", 1)[0])

    def test_a_refused_body_past_a_mebibyte_is_not_read_and_the_connection_closes(self) -> None:
        length = str(self.server.DRAIN_LIMIT + 1)
        probe, written = self._probe({"Host": "evil.example", "Content-Length": length}, b"x" * 64)
        self.assertEqual(probe.rfile.tell(), 0)
        self.assertTrue(probe.close_connection)
        self.assertIn(b"\r\nConnection: close\r\n", written)

    def test_a_refused_request_with_no_length_is_not_read_and_the_connection_closes(self) -> None:
        probe, written = self._probe({"Host": "evil.example"}, b"x" * 64)
        self.assertEqual(probe.rfile.tell(), 0)
        self.assertTrue(probe.close_connection)
        self.assertIn(b"\r\nConnection: close\r\n", written)

    def test_a_post_to_no_such_route_lets_its_body_go_too(self) -> None:
        probe, written = self._probe({"Host": "127.0.0.1", "Content-Type": "application/json",
                                      "Content-Length": "2"}, b"{}", path="/api/no-such-route")
        self.assertEqual(probe.rfile.tell(), 2)
        self.assertIn(b" 404 ", written.split(b"\r\n", 1)[0])

    def test_a_length_of_more_than_eighteen_digits_is_too_large(self) -> None:
        # Python 3.12 refuses to turn more than 4300 digits into a number,
        # and the ValueError went uncaught: the connection dropped unanswered.
        json_type = {"Content-Type": "application/json"}
        for length in ("9" * 19, "1" * 5000):
            status, _ = self._send("POST", "/api/records/undo", None, json_type, length=length)
            self.assertEqual(status, 413, len(length))


class TestTheFinalReviewsFindings(ServedApp):
    """What the whole-branch review found after the security review's fixes:
    the estate's path in answers that succeeded, a blank user header that
    turned the sign-in off, and the security review's cheap Lows."""

    HEADER = "X-Terrane-User"

    def tearDown(self) -> None:
        for token in list(self.server._STAGED):
            self.server._unstage(token)

    def _spellings(self) -> List[str]:
        root = str(self.server.REPO_ROOT)
        return sorted({root.lower(), root.replace("\\", "/").lower(), root.replace("/", "\\").lower()})

    def _names_no_whole_path(self, body: bytes) -> None:
        text = body.decode("utf-8").lower().replace("\\\\", "\\")
        for spelling in self._spellings():
            self.assertNotIn(spelling, text)

    # ---- I1: whole paths in answers that succeeded ----------------------------

    def _bring_in(self) -> Tuple[int, bytes]:
        """An export of one system the estate has, every field as it is,
        through Sources' steps: the importer finds it already there."""
        model, _views = self.server._load_all()
        record = model.find("SYS-STATEMENTS")[1]
        fields = ("system_id", "name", "status", "criticality", "owner_org_id")
        export = ",".join(fields) + "\n" + ",".join(str(record[f]) for f in fields) + "\n"
        data = base64.b64encode(export.encode("utf-8")).decode("ascii")
        status, body = self._post("/api/sources/read", {"name": "systems-export.csv", "data": data})
        self.assertEqual(status, 200, body[:300])
        read = json.loads(body)
        sug = read["suggestion"]
        choice = {"kind": sug["kind"], "columns": sug["columns"], "code": sug["code"], "prefix": sug["prefix"]}
        return self._post("/api/sources/bring-in", {"token": read["token"], "choice": choice})

    def test_pinned_a_second_bring_in_of_one_export_names_no_whole_path(self) -> None:
        # The importer names an existing record's file in a conflict, by its
        # whole path: the most ordinary mistake named the server's folder.
        with mock.patch.object(self.server, "PINNED", True):
            self._bring_in()
            status, body = self._bring_in()
        self.assertEqual(status, 200, body[:300])
        self.assertTrue(json.loads(body)["conflicts"])
        self._names_no_whole_path(body)

    def test_pinned_a_save_with_validation_errors_names_no_whole_path(self) -> None:
        source = self.server.api_entity_source({"id": ["SYS-STATEMENTS"]}, None)
        path = self.server.REPO_ROOT / source["path"]
        before = path.read_bytes()
        broken = re.sub(r"^owner_org_id:.*$", "owner_org_id: ORG-NOWHERE-PROBE", source["text"], count=1, flags=re.M)
        self.assertNotEqual(broken, source["text"])
        try:
            status, unpinned = self._post("/api/entity/source/save", {"id": "SYS-STATEMENTS", "text": broken})
            self.assertEqual(status, 200, unpinned[:300])
            self.assertTrue(json.loads(unpinned)["errors"])
            # Unpinned, unchanged: the errors name the file whole.
            self.assertIn(str(self.server.REPO_ROOT).lower(), unpinned.decode("utf-8").lower().replace("\\\\", "\\"))
            with mock.patch.object(self.server, "PINNED", True):
                status, pinned = self._post("/api/entity/source/save", {"id": "SYS-STATEMENTS", "text": broken})
            self.assertEqual(status, 200, pinned[:300])
            errors = json.loads(pinned)["errors"]
            self.assertTrue(any("10_MODEL" in e for e in errors), errors)
            self._names_no_whole_path(pinned)
        finally:
            path.write_bytes(before)
            self.server._load_all()

    def test_scrubbing_an_answer_walks_lists_and_mappings(self) -> None:
        root = str(self.server.REPO_ROOT)
        data = {"a": [root + os.sep + "x.yaml", {"b": (root + os.sep + "y.yaml",)}], "n": 3, "t": None}
        with mock.patch.object(self.server, "PINNED", True):
            self.assertEqual(self.server._scrub_answer(data),
                             {"a": ["x.yaml", {"b": ["y.yaml"]}], "n": 3, "t": None})
        self.assertIs(self.server._scrub_answer(data), data)

    # ---- I2: a blank user header -------------------------------------------------

    def _main(self, *argv: str) -> Tuple[int, str]:
        class Stopped:
            def __init__(self, *_args) -> None:
                pass

            def serve_forever(self) -> None:
                raise KeyboardInterrupt

            def server_close(self) -> None:
                pass

        err = io.StringIO()
        with mock.patch.object(self.server, "ALLOWED_HOSTS", set(self.server.ALLOWED_HOSTS)), \
                mock.patch.object(self.server, "REPO_ROOT", self.server.REPO_ROOT), \
                mock.patch.object(self.server, "PINNED", False), \
                mock.patch.object(self.server, "USER_HEADER", ""), \
                mock.patch.object(self.server, "Server", Stopped), \
                mock.patch.object(sys, "stderr", err), redirect_stdout(io.StringIO()):
            code = self.server.main(list(argv) + ["--root", str(self.server.REPO_ROOT)])
            self.assertEqual(self.server.USER_HEADER, "")
        return code, err.getvalue()

    def test_main_refuses_a_blank_user_header_even_when_pinned(self) -> None:
        # `--user-header "$HEADER"` with the variable unset started the app
        # with no sign-in gate at all, and said nothing.
        for blank in ("", "   "):
            code, err = self._main("--pinned", "--user-header", blank)
            self.assertEqual(code, 2, repr(blank))
            self.assertIn("--user-header", err)

    def _cmd_app(self, *argv: str) -> Tuple[int, str, List[Any]]:
        from terrane import cli

        args = cli.build_parser().parse_args(["--root", str(self.server.REPO_ROOT), "app"] + list(argv))
        started: List[Any] = []
        err = io.StringIO()
        with mock.patch("threading.Thread", side_effect=lambda *a, **k: started.append(k) or mock.Mock()), \
                mock.patch("importlib.util.spec_from_file_location", side_effect=AssertionError("loaded")), \
                mock.patch.object(sys, "stderr", err):
            code = cli.cmd_app(args)
        return code, err.getvalue(), started

    def test_the_command_refuses_a_blank_user_header_before_the_browser(self) -> None:
        for blank in ("", "  "):
            code, err, started = self._cmd_app("--pinned", "--user-header", blank)
            self.assertEqual((code, started), (2, []), repr(blank))
            self.assertIn("--user-header", err)

    def test_the_command_refuses_a_user_header_without_pinned_before_the_browser(self) -> None:
        code, err, started = self._cmd_app("--user-header", "X-U")
        self.assertEqual((code, started), (2, []))
        self.assertIn("--pinned", err)

    # ---- I3: the security review's cheap Lows ----------------------------------

    def test_a_request_carrying_the_user_header_twice_is_not_signed_in(self) -> None:
        # A proxy sets it once; a second copy is someone else's, and the
        # first of two won.
        with mock.patch.object(self.server, "USER_HEADER", self.HEADER), \
                mock.patch.object(self.server, "_overview", lambda _q: {}):
            conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
            try:
                conn.putrequest("GET", "/api/overview", skip_host=True, skip_accept_encoding=True)
                conn.putheader("Host", "127.0.0.1:%d" % self.port)
                conn.putheader(self.HEADER, "mallory@example.com")
                conn.putheader(self.HEADER, "ada@example.com")
                conn.endheaders()
                reply = conn.getresponse()
                self.assertEqual(reply.status, 401)
                self.assertEqual(json.loads(reply.read()), {"error": "sign in"})
            finally:
                conn.close()
            status, body = self._send("GET", "/api/overview", headers={self.HEADER: "ada@example.com"})
            self.assertEqual(status, 200)

    def test_a_connection_that_sends_nothing_is_closed(self) -> None:
        import socket

        self.assertEqual(self.server.Handler.timeout, 60)
        with mock.patch.object(self.server.Handler, "timeout", 0.3):
            with socket.create_connection(("127.0.0.1", self.port), timeout=10) as quiet:
                # The server gives up on the request line and closes: an
                # empty read, not this side's ten-second timeout.
                self.assertEqual(quiet.recv(1024), b"")

    def _policy(self) -> str:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
        try:
            conn.request("GET", "/index.html", headers={"Host": "127.0.0.1:%d" % self.port})
            reply = conn.getresponse()
            reply.read()
            return reply.getheader("Content-Security-Policy") or ""
        finally:
            conn.close()

    def test_pinned_the_page_may_be_framed_only_by_its_own_origin(self) -> None:
        with mock.patch.object(self.server, "PINNED", True):
            self.assertIn("frame-ancestors 'self'", self._policy())

    def test_unpinned_the_policy_is_as_it_was(self) -> None:
        self.assertNotIn("frame-ancestors", self._policy())

    def test_a_picture_opened_on_its_own_can_run_nothing(self) -> None:
        """An SVG in a tab of its own is a page of the app's own origin, and
        what it ran there could save as whoever opened it. Its marks and its
        faces are data inside it, so those still show."""
        for path in ("/api/svg?view=application-landscape", "/favicon.svg"):
            conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
            try:
                conn.request("GET", path, headers={"Host": "127.0.0.1:%d" % self.port})
                reply = conn.getresponse()
                body = reply.read()
                self.assertEqual(reply.status, 200, body[:300])
                self.assertTrue(reply.getheader("Content-Type").startswith("image/svg+xml"))
                self.assertEqual(reply.getheader("X-Content-Type-Options"), "nosniff")
                self.assertEqual(reply.getheader("Content-Security-Policy"),
                                 "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:")
            finally:
                conn.close()
        self.assertIn("script-src 'self'", self._policy())

    # ---- a refused read says nothing about writing --------------------------------

    def test_a_refused_read_says_it_is_outside_and_not_that_nothing_was_written(self) -> None:
        with self.assertRaises(self.server.ApiError) as caught:
            self.server.api_cmdb_drift({"export": ["../outside.csv"]}, {})
        self.assertEqual(caught.exception.status, 403)
        self.assertEqual(caught.exception.message, "that is outside this estate")
        with self.assertRaises(self.server.ApiError) as caught:
            self.server._held(self.server.REPO_ROOT / ".." / "x.yaml")
        self.assertEqual(caught.exception.message, "that is outside this estate; nothing was written")


_KEPT_MAPPING = """source: Portfolio
systems:
  file: '%s'
  code: App ID
  id: {prefix: SYS-, from: name}
  columns:
    Application Name: name
"""


class TestAKeptSourcesFile(ServedApp):
    """A kept source is opened again from the file its mapping names, and a
    mapping is often someone else's: `file: ../outside.csv` in one was
    joined onto the source's folder and the file beside it staged and shown.
    The engine refuses such a mapping when it reads it; the app holds the
    path it joins as well, so the one does not rest on the other."""

    def setUp(self) -> None:
        sources = self.server.REPO_ROOT / "60_SOURCES"
        self.folder = sources / "probe-outside"
        self.folder.mkdir(parents=True, exist_ok=True)
        # Beside the source's folder, not in it.
        (sources / "outside.csv").write_bytes(_PORTFOLIO)
        (self.folder / "inside.csv").write_bytes(_PORTFOLIO)

    def tearDown(self) -> None:
        for token in list(self.server._STAGED):
            self.server._unstage(token)

    def _read(self, said: str) -> Tuple[int, bytes]:
        (self.folder / "mapping.yaml").write_text(_KEPT_MAPPING % said, encoding="utf-8")
        return self._post("/api/sources/read", {"source": "probe-outside"})

    def test_a_file_in_the_folder_opens(self) -> None:
        status, body = self._read("inside.csv")
        self.assertEqual(status, 200, body[:300])
        self.assertEqual(json.loads(body)["file"], "inside.csv")

    def test_a_file_outside_the_folder_is_refused(self) -> None:
        for said in ("../outside.csv", " ../outside.csv", "..\\outside.csv",
                     (self.server.REPO_ROOT / "60_SOURCES" / "outside.csv").as_posix()):
            with self.subTest(file=said):
                before = set(self.server._STAGED)
                status, body = self._read(said)
                self.assertEqual(status, 422, body[:300])
                self.assertIn("a source's file sits in the source's own folder", json.loads(body)["error"])
                self.assertEqual(set(self.server._STAGED), before, "nothing of it was staged")

    def test_the_app_holds_the_path_it_joins_itself(self) -> None:
        """With the engine's reading of the name set aside, as for a link
        the name does not show, the app still opens nothing outside."""
        from terrane import inventory

        before = set(self.server._STAGED)
        with mock.patch.object(inventory, "_leaves_the_folder", lambda _name: False):
            status, body = self._read("../outside.csv")
        self.assertEqual(status, 403, body[:300])
        self.assertEqual(json.loads(body)["error"], "that is outside this estate")
        self.assertEqual(set(self.server._STAGED), before, "nothing of it was staged")


class TestAFirstDiagram(unittest.TestCase):
    """An estate just started has no `30_VIEWS` folder, or one with only a
    README in it. The first diagram kept on the canvas was written straight
    into the folder, which was not there, and the save answered 500; a view
    saved from the editor has always made the folder first."""

    @classmethod
    def setUpClass(cls) -> None:
        sys.path.insert(0, str(REPO / "80_APP" / "app"))
        import server

        cls.server = importlib.reload(server)

    def setUp(self) -> None:
        import shutil

        from terrane.library import LAYER_FOLDERS

        # The shipped library is a scratch copy enclosing the estate, as
        # `shipped_library: ..` names it; the estate itself is only a model.
        self.library = Path(tempfile.mkdtemp(prefix="aac-test-lib-"))
        self.addCleanup(remove_scratch, self.library, "aac-test-lib-")
        for layer in LAYER_FOLDERS:
            shutil.copytree(REPO / layer, self.library / layer,
                            ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
        self.estate = self.library / "estate"
        (self.estate / "10_MODEL").mkdir(parents=True)
        (self.estate / "10_MODEL" / "model.yaml").write_text(
            "name: Probe\nsample_estate: false\nshipped_library: ..\n", encoding="utf-8")
        patch = mock.patch.object(self.server, "REPO_ROOT", self.estate)
        patch.start()
        self.addCleanup(patch.stop)

    def _save(self) -> dict:
        return self.server.api_canvas_save({}, {"id": None, "data": {
            "title": "First diagram", "category": "Application", "kind": "diagram", "scope": {"pin": []}}})

    def test_the_first_diagram_makes_the_folder_it_is_kept_in(self) -> None:
        self.assertFalse((self.estate / "30_VIEWS").exists())
        saved = self._save()
        self.assertTrue(saved["created"])
        self.assertEqual(saved["errors"], [])
        self.assertTrue((self.estate / "30_VIEWS" / (saved["id"] + ".view.yaml")).is_file())

    def test_a_folder_with_only_a_readme_takes_it_too(self) -> None:
        (self.estate / "30_VIEWS").mkdir()
        (self.estate / "30_VIEWS" / "README.md").write_text("# Views\n", encoding="utf-8")
        saved = self._save()
        self.assertTrue((self.estate / "30_VIEWS" / (saved["id"] + ".view.yaml")).is_file())

    def test_a_views_folder_linked_out_of_the_estate_is_still_refused(self) -> None:
        """Making the folder must not be how a write leaves the estate: the
        path is held before anything is made."""
        elsewhere = Path(tempfile.mkdtemp(prefix="aac-test-link-"))
        self.addCleanup(remove_scratch, elsewhere, "aac-test-link-")
        link = self.estate / "30_VIEWS"
        try:
            os.symlink(elsewhere, link, target_is_directory=True)
        except (OSError, NotImplementedError) as exc:
            raise unittest.SkipTest("this platform refuses a symbolic link here: %s" % exc)
        # The link goes before the scratch folders do, so their removal
        # never walks into the folder it names.
        self.addCleanup(os.unlink, link)
        with self.assertRaises(self.server.ApiError) as caught:
            self._save()
        self.assertEqual(caught.exception.status, 403)
        self.assertEqual(os.listdir(elsewhere), [])


class TestAFirstShape(ServedApp):
    """An estate that names a library of its own (`library_paths: [library]`)
    starts with that library empty. The first product kept as a shape was
    written into `library/20_ARCHETYPES`, which was not there, and the save
    answered 500; a shape saved from its editor has always made the folder."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        root = cls.server.REPO_ROOT
        config = root / "10_MODEL" / "model.yaml"
        config.write_text(config.read_text(encoding="utf-8").rstrip("\n") + "\nlibrary_paths: [library]\n",
                          encoding="utf-8", newline="\n")
        (root / "library").mkdir()

    def test_the_first_shape_makes_the_folder_it_is_kept_in(self) -> None:
        root = self.server.REPO_ROOT
        self.assertEqual(os.listdir(root / "library"), [])
        status, body = self._post("/api/assemble/create", dict(
            _ASSEMBLY, id="PRD-FIRST-SHAPE", saveShape={"id": "first-shape", "title": "First shape"}))
        self.assertEqual(status, 200, body[:400])
        self.assertEqual(json.loads(body)["errors"], [])
        self.assertTrue((root / "library" / "20_ARCHETYPES" / "first-shape.yaml").is_file())
        model, _views = self.server._load_all()
        self.assertIn("first-shape", model.archetypes)
        # In the estate's own library, and not the shipped one beside it.
        self.assertFalse((root / "20_ARCHETYPES" / "first-shape.yaml").exists())


if __name__ == "__main__":
    unittest.main()
